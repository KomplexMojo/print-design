"""Fusion 360 script: build the demo stock from the User Parameters ("Hybrid" restyle).

Run after fusion_load_params.py in the same design. Every sketch point is pinned by two
driving dimensions whose expressions are User Parameter expressions, so changing a
parameter (or re-running the loader with a new fit record) moves the geometry. Features
(extrudes, fillets, chamfers) take their sizes from parameter expressions too. Nothing is
typed as a number except the sketch datum (a fixed point 1000 mm below and behind the
trigger, so every dimension stays positive whatever sign a coordinate has).

Layout (see README.md §5 and §10):
  root      = skeleton: user parameters, the side-outline sketch with the two split lines
  rear_stock / main_body / forestock = rigid components (PAHT-CF); each extrudes its own
              region of the shared outline and adds its own features
  action_cradle = the only part that touches the barrelled action: receiver bed, bedding-screw pillars,
              trigger slot and magazine well. Its dimensions are the act_* parameters, which the loader
              fills from the preset for the fit record's action type (stock_params.ACTIONS). It drops into
              a pocket of fixed section in the main body and is fused to it for printing (FUSE_ACTION).
  tpu_grip / tpu_prone_pad = soft parts (TPU) carried on rigid cores; grip_cap locks the sleeve
  hardware_M6 = bolts and nuts, for reading the joints only

Style ("Hybrid", Darren 2026-11-24): flowing rigid surfaces (profile corners rounded with
parameter radii, a faceted and rounded belly under the forend, rounded side edges) combined
with straight-edged geometric windows (truss windows in the butt, the block window, the row
of spare-mag slots).

Handedness: every lateral feature uses face_side / bolt_dir signed planes and distances.
Nothing is mirrored.

Demo shortcuts (flag in the doc, not in the print model): no teardrop holes, no trigger slot,
no front harness mount, grip and pad surfaces are smooth (no finger grooves or texture yet).
"""

import math
import os
import sys

import adsk.core
import adsk.fusion

DATUM = 1000.0  # mm
OBSOLETE_PARAMS = ("snap_bead", "chk_bungee_win", "bcl_depth", "bcl_exit", "bcl_jaw", "bcl_len", "bcl_well_d", "bcl_wide", "bcv_back", "bcv_front", "bcv_half", "bcv_tail", "chk_bungee_bolt", "chk_clip_depth", "chk_clip_tab", "clip_bar_w", "clip_bead", "clip_end", "clip_lip_t", "clip_ramp", "clip_slot_w", "clip_tab_half", "clip_tab_len", "clip_tab_t", "snap_fit", "snap_lip", "snap_r", "snap_t", "round_dz", "round_dx", "chk_round_bed", "round_dy", "chk_round_cbore", "chk_round_action", "chk_round_ibu",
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
FUSE_BLOCK = False   # True joins the standing block into the main body (the printed part)
FUSE_HANDSTOP = False  # True joins the hand stop into the forestock (the printed part); False keeps it apart for review
FUSE_ACTION = False  # True joins the action cradle into the main body (the printed part); False keeps it apart for review
# Marking (Darren 2026-11-29): athlete name, club and a configuration serial, debossed on the main body's mag side
# below the flute. Name and club come from the fit record (client.name / client.club_nation, stored by the loader as
# design attributes); a non-empty value here overrides it, like a [manual] parameter. The serial is derived, never typed:
# stock_params.config_serial(every user parameter, name, club, STOCK_REVISION). README §15.
STOCK_REVISION = os.environ.get("STOCK_REVISION", "r49")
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
#   1 = skeleton: the r42-r57 butt, one thickness opened by two windows (README §10 "Organic butt").
#   2 = swept fork: a solid core from the rear joint back to a fork, an open belly under it, one rounded teardrop window
#       between the comb and a 20 mm lower arm that sweeps down into the hook root (README §17).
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
        "sling_hole_inset": "17 mm", "sling_grom_d": "12 mm", "sling_grom_h": "5.5 mm"},
    2: {"label": "Anschütz", "sling_tab_w": "40 mm", "sling_tab_t": "3.5 mm", "sling_hole_d": "5.5 mm",
        "sling_hole_inset": "17 mm", "sling_grom_d": "12 mm", "sling_grom_h": "5.5 mm"},
}
SLING_TYPE = int(os.environ.get("SLING_TYPE", "1"))   # run() uses the fit record's sling_type when SLING_TYPE is unset
_ST = SLING_TYPES[SLING_TYPE]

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
    ("barrel_d", "mm", "22 mm", "[manual] locked: set by the action, not by the athlete"),
    ("barrel_float", "mm", "3 mm", "[manual] r48 (#22, #9): barrel channel dia 28 (collar dia 24.2 x 10.1, barrel 18.05)"),
    ("chk_holder_joint", "mm", "mag_holder_start - front_split - 5 mm", "[manual] the spare-mag slots start ahead of the front joint"),
    ("chk_holder_hand", "mm", "0 mm", "[manual] superseded: the prone pad sits below the slots, so the two no longer compete"),
    ("chk_rail_handstop", "mm", "0 mm", "[manual] superseded by the chk_harness_* checks"),
    ("mag_side", "", "-face_side", "[demo] side of the spare-mag slots: +1 = shooter's right, -1 = left. Default is the side away from the face; set +1 or -1 to choose. The slots always sit in the same place along the forestock"),
    ("sight_line_above_bore", "mm", "45 mm", "[manual] measured (Darren 2026-11-28, #15): bore centre to rear sight aperture centre"),
    ("forend_tip", "mm", "455 mm", "[manual] locked: forestock length; the hand stop moves along it"),
    ("forend_depth", "mm", "62 mm", "[manual] restyle: 6 mm webs above and below the mag slots; IBU MC 3.1.6.4 a"),
    ("grip_depth", "mm", "40 mm * grip_circumference / 125.7 mm", "[manual] fitted: front to back, scales with the girth (40 mm at 125.7 mm); grows toward the palm, the front stays put"),
    ("grip_width", "mm", "36 mm * grip_circumference / 125.7 mm", "[manual] fitted: side to side, scales with the girth (36 mm at 125.7 mm)"),
    ("grip_length", "mm", "m_J", "[manual] fitted: grip length = hand breadth J; IBU 140 mm depth caps it (chk_depth_grip)"),
    ("grip_swell", "mm", "m_G / 20", "[manual] fitted: palm swell depth on the grip's back = palm length G / 20 (starting rule, tune after the first print)"),
    ("grip_angle_deg", "deg", "78 deg", "[manual] restyle: raked like current biathlon grips"),
    ("mag_holder_start", "mm", "242 mm", "[manual] r59 (Darren 2026-12-07): row moved 20 mm forward, away from the front joint seam (was 222 since r2)"),
    ("mag_holder_wall", "mm", "8 mm", "[manual] web between the spare-mag slots, re-spaced for the 36 mm slots"),
    ("mag_holder_top", "mm", "-20 mm", "[manual] r48: 1 mm lower, so the Ø28 barrel channel keeps a 6 mm web over the slots"),
    ("min_wall", "mm", "6 mm", "[demo] thinnest structural web allowed in PAHT-CF"),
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
    ("comb_rise", "mm", "18 mm", "[demo] length of the ramp from the bolt flat up to the comb"),
    ("wrist_step", "mm", "10 mm", "[demo] length of the ramp from the bolt flat up to the stock top beside the action; it starts at the action's rear"),
    ("comb_length", "mm", "lop_heel + bolt_clear_x - comb_rise", "[manual] derived: the comb starts behind the bolt's travel and the thumb, whatever the length of pull"),
    ("chk_wrist_socket", "mm", "wrist_top - (rear_tongue_y + rear_tongue_height / 2) - 5 mm", "[demo] 5 mm of wall between the bolt flat and the rear joint socket"),
    ("comb_front_r", "mm", "24 mm", "[demo] the comb turns down to the bolt flat in an S-curve of two of these rounds"),
    ("chk_comb_flat", "mm", "comb_length - top_hook_root - top_hook_fall - 80 mm", "[demo] USER-FITTED RANGE: at least 80 mm of level comb left for the cheek"),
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
    ("grip_front_x", "mm", "-trigger_reach + 20 mm", "[demo] derived: grip front at its top; fixed, so the trigger reach and the rigid front strip never move with the hand"),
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
    ("round_x0", "mm", "-202 mm", "[demo] r58: mouth centre of the front bore on the comb side"),
    ("round_pitch", "mm", "10 mm", "[demo] r58: bore pitch along the stock (row of six, front to back)"),
    ("round_y0", "mm", "comb_top - 10 mm", "[demo] r63 (Darren 2026-12-08): row centre 10 mm below the comb top (was 15), raised 5 mm with the bungee clamp"),
    ("round_count", "", "6", "[demo] spare rounds in the row"),
    ("round_mouth_w", "mm", "round_bore_d / cos(round_tilt)", "[demo] derived: length of the slanted mouth along the stock"),
    ("flute_x1", "mm", "marking_start - 10 mm", "[demo] derived: front end of the main body's flutes and the marking band, short of the IBU marking surface (r58: back to the pre-r56 extent)"),
    ("chk_flute_mark", "mm", "marking_start - flute_x1 - 5 mm", "[demo] MC 3.1.6.4 l: the flutes stop before the marking surface"),
    ("grip_z0", "mm", "-face_side * (grip_offset + grip_width / 2)", "[demo] derived: away-side skin of the grip"),
    ("grip_round", "mm", "(2 * (grip_depth + grip_width) - grip_circumference) / (8 - 2 * PI)",
     "[demo] derived: corner round that makes the grip girth equal grip_circumference (PI * M)"),
    ("grip_back_r", "mm", "grip_length * grip_length / (8 * grip_swell) + grip_swell / 2", "[demo] derived: arc of the grip's back that bulges grip_swell"),
    ("chk_grip_round", "mm", "grip_width / 2 - grip_round - 1 mm", "[demo] the girth round fits the grip width"),
    ("chk_depth_grip", "mm", "ibu_depth_max + grip_top_y - grip_length",
     "[demo] MC 3.1.6.4 a read strictly: grip bottom within 140 mm of the bore"),
    # ---- trigger guard and standing block (Darren 2026-11-24: the block is an extension of the guard base)
    ("guard_open_h", "mm", "24 mm", "[demo] trigger guard opening height: compact, close under the action"),
    ("guard_front_x", "mm", "27 mm", "[demo] front of the guard's front leg"),
    ("guard_bar", "mm", "9 mm", "[demo] trigger-guard rail thickness; the rail is the top of the standing block"),
    ("guard_rake", "mm", "4 mm", "[demo] guard front leg thickness over the bar"),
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
    ("sweep_len", "mm", "16 mm", "[demo] DECIDED: the guard's front leg sweeps down into the block top over this length (rigid, concave)"),
    ("blk_heel_x", "mm", "guard_front_x + sweep_len", "[demo] derived: end of the guard-to-block sweep"),
    ("rail_taper_len", "mm", "18 mm", "[demo] the guard rail narrows over this length before it meets the grip"),
    ("rail_taper_w", "mm", "4 mm", "[demo] half-width the rail narrows to inside the grip"),
    ("chk_plug_floor", "mm", "-act_trig_depth - (finger_hole_y1 + plug_h) - 1.5 mm", "[demo] stock left between the trigger pocket floor and the lower unit's plate"),
    ("guard_blend_r", "mm", "14 mm", "[demo] radius that blends the guard rail into the block's rear face"),
    ("guard_round", "mm", "4 mm", "[demo] edge round on the guard and on the standing block (one radius, so their surfaces line up)"),
    ("rel_front_x", "mm", "guard_front_x - guard_rake - guard_bar", "[demo] derived: front of the trigger opening"),
    ("finger_hole_x1", "mm", "rel_front_x", "[manual] trigger opening front"),
    ("blk_rear_x", "mm", "rel_front_x - blk_tuck", "[demo] derived: rear face of the standing block, under the front of the trigger opening"),
    ("blk_rake", "mm", "0 mm", "[demo] the block's rear face is vertical, so the rail's quarter-round meets it tangentially"),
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
    ("chk_sweep_bolt", "mm", "act_screw_rear_x - (act_head_d + 2 mm) / 2 - guard_front_x", "[demo] scan r47: the rear bolt sits under the rigid sweep (as on the factory stock); its key hole stays ahead of the guard's front leg"),
    # ---- hand stop
    ("hs_rake", "mm", "14 mm", "[demo] hand-stop front face leans by this much"),
    ("forend_fore_depth", "mm", "50 mm", "[demo] bore to the forend underside ahead of the drop belly (the hand's forend)"),
    ("handstop_height", "mm", "32 mm", "[manual] r59: hand stop depth below the forend, now one piece with the old 7 mm sling clamp plate (25 + 7), so the outline and IBU depth are unchanged"),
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
    ("hs_width", "mm", "sling_tab_w + 8 mm", "[demo] derived: hand-stop width, 4 mm of wall each side of the tab"),
    ("chk_hs_width", "mm", "body_width - hs_width", "[demo] the hand stop is no wider than the forend"),
    ("chk_sling_ibu", "mm", "ibu_sling_max - sling_tab_w", "[demo] IBU: sling no wider than 40 mm"),
    ("chk_sling_wall", "mm", "(hs_width - sling_slot_w) / 2 - 3 mm", "[demo] at least 3 mm of side wall beside the sling slot"),
    ("chk_sling_chan", "mm", "sling_hole_inset - sling_chan_w / 2 - 2 mm", "[demo] the grommet channel's round end stays behind the slot's front"),
    ("hs_round", "mm", "4 mm", "[demo] edge round on the hand stop"),
    ("hs_rear_r", "mm", "16 mm", "[demo] the hand stop's rear face is rounded to this radius, seen from below: the web between thumb and forefinger rests against it in prone"),
    ("chk_hs_rear", "mm", "hs_width / 2 - hs_rear_r - 2 mm", "[demo] the rear rounding leaves a flat for the sling tab to leave through"),
    ("tip_sweep_x", "mm", "handstop_position + handstop_length + hs_rake + 14 mm", "[demo] derived: where the forend underside turns up to the nose"),
    # ---- spare-mag slots
    ("mag_slot_len", "mm", "36 mm", "[demo] spare-mag holder slot length along the forestock (Darren, measured 2026-11-24)"),
    ("mag_slot_h", "mm", "9.5 mm", "[demo] spare-mag holder slot height (Darren, measured 2026-11-24)"),
    ("mag_slot_r", "mm", "4 mm", "[demo] decided (Darren 2026-11-28, #18): corner radius of the spare-mag slots, from the factory slot"),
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
    ("mnub_proud", "mm", "0.8 mm", "[demo] decided (#19): the nub stands this proud of the slot wall"),
    ("mnub_depth", "mm", "14 mm", "[demo] decided (#10): indent centre about 14 mm in from the base-plate face (check at the test print)"),
    ("chk_mtab_root", "mm", "mag_slot_depth - (mtab_d0 + mtab_len) - 8 mm", "[demo] the tab's root sits well inside the slot"),
    ("chk_mnub_on_tab", "mm", "mtab_d0 + mtab_len - mnub_depth - mnub_d", "[demo] the nub sits on the tab, toward its free end"),
    ("mag_lead_r", "mm", "2.5 mm", "[demo] rounded lead-in round the mouth of each spare-mag slot (Darren 2026-11-24); the web between slots keeps a 3 mm flat"),
    ("chk_mag_pad_lead", "mm", "mag_pad_end - mag_pad_round - mag_lead_r", "[demo] room on the pad's end border for its edge round and the slot lead-in"),
    ("harness_rail_y", "mm", "-10 mm", "[manual] harness rail inserts moved above the mag slots, which now reach to within 8 mm of the face side"),
    ("chk_slot_wall", "mm", "body_width + mag_pad_h - mag_slot_depth * cos(mag_slot_tilt) - mag_slot_len / 2 * sin(mag_slot_tilt) - min_wall", "[demo] wall left on the face side behind the deepest corner of the tilted mag slots"),
    ("chk_rail_slots", "mm", "(harness_rail_y - insert_hole_d / 2) - mag_holder_top - 3 mm", "[demo] harness inserts clear above the mag slots"),
    ("chk_slot_channel", "mm", "-(barrel_d / 2 + barrel_float) - mag_holder_top - min_wall",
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
    ("chk_butt_windows", "mm", "(rs_win_front_x - rs_win_rear_x) - frame_rib - 2 * 30 mm", "[demo] room for the two windows in the butt"),
    ("rs_rib1_x", "mm", "rs_win_rear_x + 0.26 * (rs_win_front_x - rs_win_rear_x)", "[demo] derived: rear rib centre at the window top"),
    ("rs_rib2_x", "mm", "rs_win_rear_x + 0.5 * (rs_win_front_x - rs_win_rear_x)", "[demo] derived: centre of the single rib at the window top"),
    ("rs_win_low_y", "mm", "butt_bot_y + frame_web", "[demo] derived: lowest window edge, above the toe"),
    # prone strap tie-off (Darren 2026-11-26): the strap runs from the hand stop under the grip and the standing block to
    # the back of the stock; its bungee end is tied through this hole in the toe of the butt
    ("strap_hole_x", "mm", "-lop_heel + 22 mm", "[demo] prone-strap bungee hole, behind the trigger (in the toe, below the rear window)"),
    ("strap_hole_y", "mm", "butt_bot_y - 8 mm", "[demo] prone-strap bungee hole height"),
    ("strap_hole_d", "mm", "6 mm", "[demo] prone-strap bungee hole: takes a 3 to 4 mm shock cord"),
    ("strap_hole_round", "mm", "1.5 mm", "[demo] round on both hole edges so the cord does not chafe"),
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
    ("fork_arm_t", "mm", "20 mm", "[demo] swept fork: lower arm thickness, square to its edge (the window's lower edge is concentric)"),
    ("fork_win_r", "mm", "fork_arm_r + fork_arm_t", "[demo] derived: radius of the window's lower edge"),
    ("fork_tip_x", "mm", "-286 mm", "[demo] swept fork: the window's forward tip (the fork node)"),
    ("fork_tip_y", "mm", "fork_cy + sqrt(fork_win_r ^ 2 - (fork_tip_x - fork_cx) ^ 2)", "[demo] derived: the tip sits on the window's lower edge"),
    ("fork_tip_r", "mm", "15 mm", "[demo] swept fork: round of the window's tip (the teardrop point)"),
    ("fork_comb_h", "mm", "22 mm", "[demo] swept fork: comb depth above the window's rear top corner"),
    ("fork_win_top", "mm", "comb_top - fork_comb_h", "[demo] derived: the window's rear top corner height"),
    ("fork_post_top_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius ^ 2 - (fork_win_top + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4)",
     "[demo] derived: the window's rear edge starts plate_thickness ahead of the plate face"),
    ("fork_win_low_y", "mm", "-115 mm", "[demo] swept fork: lowest point of the window, where its rear edge meets the lower edge"),
    ("fork_win_low_x", "mm", "fork_cx - sqrt(fork_win_r ^ 2 - (fork_win_low_y - fork_cy) ^ 2)", "[demo] derived: on the lower edge"),
    ("fork_post_low_x", "mm", "-lop_heel + plate_thickness + sqrt(buttplate_curve_radius ^ 2 - (fork_win_low_y + buttplate_drop) ^ 2) - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4)",
     "[demo] derived: plate_thickness ahead of the plate face at the window's lowest point"),
    ("chk_fork_arm", "mm", "fork_arm_t - 16 mm", "[demo] r58: swept fork lower arm at least 16 mm thick, square to its edge"),
    ("chk_fork_post", "mm", "fork_win_low_x - fork_post_low_x", "[demo] r58: plate post at least plate_thickness at the window's foot (its top corner is exact)"),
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
    ("act_pillar_len", "mm", "17 mm", "[demo] bedding pillars (front and rear), whole-mm cut length (Darren 2026-11-30): from the head seat up through the cradle to the bed, so the action bears on it (r50's shank-only cradle hole reverted); it sets act_cbore"),
    ("act_cbore", "mm", "forend_depth - act_bed_w / 2 - act_pillar_len", "[demo] derived: head seat depth from the underside, set by the 17 mm pillar ending at the bed (29.905; #12 bolt reach was 29.91)"),
    ("act_cbore_d", "mm", "act_head_d + 1 mm", "[demo] #12: head counterbore dia 11 for the 10 mm DIN 7984 head"),
    ("act_bolt_hole_d", "mm", "act_screw_d + 2 * fit_slide + hole_shrink", "[demo] derived: printed clearance hole for the 6 mm action bolt (the 6.84 mm reading was the hole in the wood stock)"),
    ("act_pillar_id", "mm", "7 mm", "[demo] bedding pillar bore: 10 x 1.5 mm aluminium tube"),
    ("act_pillar_bore_d", "mm", "act_pillar_d + 2 * fit_press", "[demo] derived: printed bore for the pillar, press fit and bedded in epoxy"),
    ("chk_pillar_head", "mm", "act_pillar_d - act_head_d", "[demo] the bolt head bears on the pillar, not on plastic"),
    ("chk_pillar_bolt", "mm", "act_pillar_id - act_screw_d - 0.5 mm", "[demo] the bolt passes through the pillar"),
    ("chk_bolt_clamp", "mm", "forend_depth - act_cbore - act_bed_r - 15 mm", "[demo] at least 15 mm of solid stock between the bolt head seat and the bed"),
    ("chk_head_action", "mm", "act_cbore - act_head_h", "[demo] no-snag: action bolt heads below the underside"),
    ("cap_head_d", "mm", "8.5 mm", "[demo] M5 low-head cap screw: head diameter"),
    ("cap_head_h", "mm", "3.5 mm", "[demo] M5 low-head cap screw: head height"),
    ("sling_cbore", "mm", "4 mm", "[demo] recess in the hand stop's underside for the M5 sling bolt head"),
    ("sling_floor_t", "mm", "sling_cbore + 2.5 mm + sling_grom_p", "[demo] derived: hand stop underside to the slot floor (head recess, 2.5 mm under it, grommet)"),
    ("m5_nut_af", "mm", "8 mm", "[demo] M5 hex nut across flats, ISO 4032"),
    ("m5_nut_m", "mm", "4.7 mm", "[demo] M5 hex nut thickness, ISO 4032 (a 4 mm DIN 934 nut also fits)"),
    ("sling_bolt_len", "mm", "20 mm", "[demo] DIN 7984 M5 x 20 sling bolt (catalogue length; the nut position follows it)"),
    ("hs_bot_y", "mm", "-forend_fore_depth - handstop_height", "[demo] derived: hand stop underside"),
    ("sling_slot_y", "mm", "hs_bot_y + sling_floor_t", "[demo] derived: sling slot floor"),
    ("sling_chan_y", "mm", "sling_slot_y + sling_slot_h / 2 - sling_chan_h / 2", "[demo] derived: grommet channel floor (channel centred on the tab)"),
    ("sling_nut_y", "mm", "hs_bot_y + sling_cbore + sling_bolt_len - m5_nut_m - 1 mm", "[demo] derived: underside of the captive nut; the bolt ends 1 mm past the nut"),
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
    ("barrel_r", "mm", "barrel_d / 2 + barrel_float", "[demo] derived: half-round barrel channel radius"),
    ("chk_cradle_side", "mm", "(body_width - cradle_w) / 2 - 3 mm", "[demo] main-body wall beside the cradle"),
    ("chk_pillar_guard", "mm", "act_screw_rear_x - act_pillar_d / 2 - guard_front_x", "[demo] rear bolt pillar ahead of the trigger guard leg, so a key reaches it past the standing block"),
    ("chk_key_pillar", "mm", "act_key_x - (act_screw_rear_x + act_pillar_d / 2) - 2 mm", "[demo] cross key ahead of the rear bolt pillar"),
    ("chk_pillar_front", "mm", "action_front - (act_screw_front_x + act_pillar_d / 2) - 2 mm", "[demo] front bolt pillar inside the cradle"),
    ("chk_mag_key", "mm", "mag_well_x0 - fit_slide - (act_key_x + act_key_w) - 2 mm", "[demo] magazine well ahead of the cross key"),
    ("chk_trig_rear", "mm", "trigger_slot_x0 - (grip_front_x - grip_lean * (grip_top_y - finger_hole_y1))",
     "[demo] the trigger opening ends at the rear of the guard opening, just ahead of the grip front"),
    ("chk_trig_front", "mm", "rel_front_x - trigger_slot_x1", "[demo] the trigger opening stays inside the guard opening"),
    ("chk_trig_pocket", "mm", "(act_trig_w - trigger_slot_width) / 2 - act_trig_off - 1.5 mm", "[demo] the trigger opening is inside the off-centre trigger pocket, with at least a 1.5 mm ledge each side (factory stock: 1.6)"),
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
    ("mini_boss_h", "mm", "mini_lip_t + mini_track_h", "[demo] derived: the boss stands this far off the side of the forestock; the T-slot's floor is the side's own surface"),
    ("mini_boss_round", "mm", "3 mm", "[demo] no-snag: round on the boss's outer edges"),
    ("mini_boss_corner", "mm", "5 mm", "[demo] no-snag: round on the boss's four corners"),
    ("chk_harness_front_lo", "mm", "harness_front_position - mini_block_len / 2 - mini_entry_len - mini_wall - handstop_position", "[demo] USER-FITTED RANGE: the harness boss sits ahead of the prone pad"),
    ("chk_harness_front_hi", "mm", "forend_tip - tip_rake - tip_round - 2 mm - (harness_front_position + mini_block_len / 2 + 0.5 mm + mini_wall)", "[demo] USER-FITTED RANGE: the harness boss ends behind the forend's rounded nose"),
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
    ("belly_ramp", "mm", "15 mm", "[demo] r48: 16 -> 15 so the rear bolt (35.4) still sits on the flat belly. Length of the ramp from the wrist underside down to the belly, ahead of the guard opening"),
    ("chk_ramp_bolt", "mm", "act_screw_rear_x - act_cbore_d / 2 - (rel_front_x + belly_ramp)", "[demo] the rear bolt counterbore sits on the flat belly, ahead of the ramp"),
    ("cusp_r", "mm", "2 mm", "[demo] #23: round on the cusps where the front bolt counterbore meets the magazine well and its flare"),
    ("safety_x", "mm", "bolt_notch_x + bolt_notch_length / 2 + 9 mm", "[demo] cradle fit 2026-11-29/30 (r51: front end 6 mm further forward, the lever could not swing its full travel): safety lever centre about 6 mm ahead of the bolt-notch front end (PLA fit photo; the 86.6 reading put it 26 mm too far back, inside the bolt notch)"),
    ("safety_len", "mm", "30 mm", "[demo] #35 + fit 2026-11-29/30 (rear end unchanged, front end +6): notch length along the bore (16 mm lever + 4 mm each end, margin for the photo estimate)"),
    ("safety_d", "mm", "4.5 mm", "[demo] #35: notch depth into the side wall (lever 3.5 off the receiver + 1)"),
    ("safety_drop", "mm", "act_bed_r + 6 mm", "[demo] #35: the notch runs down past the bed line to clear the lever's hook under the action"),
    ("safety_side", "", "bolt_dir", "[demo] side of the safety lever (+1 right): bolt side, confirmed by the PLA fit photo 2026-11-29"),
    ("chk_safety_trig", "mm", "safety_x - safety_len / 2 - act_trig_x0", "[demo] the safety notch lies over the trigger pocket"),
    ("bungee_d", "mm", "8 mm", "[demo] measured (#17): harness bungee cord"),
    ("bungee_hole_d", "mm", "9.5 mm", "[demo] #17: holes for the 8 mm cords"),
    ("bungee_pitch", "mm", "28 mm", "[demo] measured (#17): hole centres, one above the other (factory)"),
    ("bungee_x_skel", "mm", "rs_win_front_x + 9 mm", "[demo] skeleton butt: the old cord position, ahead of the front window. r62: the clamp layout does not fit the hidden skeleton (no room between its front window and the wrist flare), so it gets no cord holes until it is reworked"),
    ("bungee_x_fork", "mm", "fork_core_x - 5 mm", "[demo] r58 swept fork: the cord holes in the solid core; r62: forward so the grooves and clamp bar clear the window tip"),
    ("bungee_x", "mm", "bungee_x_fork" if BUTT_TYPE == 2 else "bungee_x_skel", "[demo] derived: the cord holes of the visible butt"),
    ("bungee_y_skel", "mm", "rear_tongue_y", "[demo] skeleton butt: the two cords straddle the rear joint line"),
    ("bungee_y_fork", "mm", "round_y0 - 29 mm", "[demo] r63: follows the spare rounds up 5 mm (Darren: clamp was too close to the underside); cord pair centre, low enough that the clamp bar stays 4 mm under the spare rounds"),
    ("bungee_y", "mm", "bungee_y_fork" if BUTT_TYPE == 2 else "bungee_y_skel", "[demo] derived: the cord pair centre of the visible butt"),
    ("bungee_round", "mm", "2 mm", "[demo] #17: rounded hole mouths"),
    # r62 (Darren 2026-12-07, from his factory stock photo): the cords pass straight through the butt and run down the
    # back face (mag side) toward the butt plate in open grooves; they converge side by side under a printed clamp bar
    # that two DIN 7984 M5 x 20 low-head bolts pull down into captive ISO 4032 nuts. The bar sits flush in a pocket,
    # the heads sit in counterbores, the nuts in hex pockets on the harness face. Replaces the r60/r61 cleat and cover.
    ("bcp_conv", "mm", "18 mm", "[demo] r62: the grooves run this far back from the holes while converging to the bar"),
    ("bcp_cord_dy", "mm", "5 mm", "[demo] r62: each cord centre under the bar, this far from the pair centre (cords side by side)"),
    ("bcp_bar_w", "mm", "12 mm", "[demo] r62: clamp bar width along the stock (rounded ends)"),
    ("bcp_bolt_dy", "mm", "15.5 mm", "[demo] r62: clamp bolts this far each side of the pair centre, outside the cords"),
    ("bcp_bar_l", "mm", "2 * bcp_bolt_dy + bcp_bar_w", "[demo] derived r62: clamp bar length across the stock"),
    ("bcp_bar_t", "mm", "6 mm", "[demo] r62: clamp bar thickness, flush in its pocket"),
    ("bcp_squeeze", "mm", "1.5 mm", "[demo] r62: how far the bar presses each 8 mm cord into its groove"),
    ("bcp_groove_d", "mm", "bcp_bar_t + bungee_d - bcp_squeeze", "[demo] derived r62: groove depth from the back face"),
    ("bcp_tail", "mm", "4 mm", "[demo] r62: groove run past the bar before its round end, where the tails leave"),
    ("bcp_cbore", "mm", "4 mm", "[demo] r62: head counterbore depth in the bar (DIN 7984 M5 head 3.5, 0.5 below the face)"),
    ("bcp_bolt_len", "mm", "20 mm", "[demo] r62: DIN 7984 M5 x 20 clamp bolts (catalogue length; the nut position follows it)"),
    ("bcp_nut_z", "mm", "bcp_cbore + bcp_bolt_len - 1 mm - m5_nut_m", "[demo] derived r62: nut depth from the back face; the bolt ends 1 mm past the nut"),
    ("bcp_reach", "mm", "bcp_conv + bcp_bar_w + 1 mm + bcp_tail + bungee_hole_d / 2", "[demo] derived r62: reach of the grooves behind the hole centre"),
    ("chk_bcp_nut_recess", "mm", "butt_w - (bcp_nut_z + m5_nut_m) - 1 mm", "[demo] r62: the nut sits at least 1 mm inside the harness face (the bolt tip stays inside too)"),
    ("chk_bcp_wall", "mm", "bcp_bolt_dy - cap_screw_d / 2 - (bcp_cord_dy + bungee_hole_d / 2) - 2 mm", "[demo] r62: wall between each clamp bolt and the cord grooves"),
    ("chk_bcp_groove_wall", "mm", "butt_w - bcp_groove_d - 10 mm", "[demo] r62: at least 10 mm of butt behind the grooves"),
    ("chk_fork_bungee_win", "mm", "(bungee_x_fork - bcp_reach) - fork_tip_x - 1 mm", "[demo] r62 swept fork: the grooves end ahead of the window tip, clear of its rim rounds"),
    ("chk_fork_bungee_under", "mm", "(bungee_y_fork - bungee_pitch / 2 - bungee_hole_d / 2) - (fork_cy + sqrt(fork_arm_r ^ 2 - (bungee_x_fork - fork_cx) ^ 2)) - butt_round - 1 mm",
     "[demo] r58 swept fork: the lower hole stays above the rounded core underside"),
    ("chk_fork_bar_under", "mm", "(bungee_y_fork - bcp_bar_l / 2) - (fork_cy + sqrt(fork_arm_r ^ 2 - (bungee_x_fork - bcp_conv - bcp_bar_w - 1 mm - fork_cx) ^ 2)) - butt_round - 1 mm",
     "[demo] r62 swept fork: the clamp bar stays above the rounded core underside"),
    ("chk_round_bungee", "mm", "(round_y0 - round_bore_d / 2) - (bungee_y_fork + bcp_bar_l / 2) - 4 mm",
     "[demo] r62: at least 4 mm between the spare-round bores and the clamp bar / holes below them"),
    ("chk_round_wall", "mm", "butt_w - round_depth * cos(round_tilt) - round_bore_d / 2 * sin(round_tilt) - 4 mm", "[demo] r58: at least 4 mm of wall between the bore ends and the cheek side"),
    ("chk_round_top", "mm", "comb_top - (round_y0 + round_bore_d / 2) - 4 mm", "[demo] r58: at least 4 mm of comb above the bores"),
    ("chk_round_comb", "mm", "(-lop_heel + comb_length) - (round_x0 + round_mouth_w / 2) - 2 mm", "[demo] r58: the front mouth stays behind the comb front, on the full-depth comb"),
    ("chk_round_window", "mm", "(round_x0 - (round_count - 1) * round_pitch - round_mouth_w / 2 - round_depth * sin(round_tilt)) - fork_tip_x - 4 mm", "[demo] r58: the bores stay clear of the fork window"),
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
    ("chk_mark_ibu", "mm", "marking_start - mark_x1 - 5 mm", "[demo] MC 3.1.6.4 l: the name and serial stay off the IBU marking surface (its sticker area)"),
    ("chk_mark_floor", "mm", "mark_bot - (-forend_depth + body_round + belly_h + 1 mm)", "[demo] line 2 stays on the flat, above the bottom round and belly facet"),
    # ---- rear joint bolt (Darren 2026-11-30, r53): replaces the M6 x 150 along the bore, whose head no key could reach.
    # One ISO 4762 M6 x 100 runs straight up from a recess in the grip base, through the lower unit, the main body under
    # the socket, the rear stock's dovetail tail, into a captive ISO 4032 nut above the tail. The nut drops in from the
    # action inlet (through the cradle floor) and the receiver sits over it. The bolt locks the tail; the 1:20 taper seats it.
    ("rjg_bolt_len", "mm", "100 mm", "[demo] ISO 4762 M6 x 100 (A2), rear joint bolt up through the grip"),
    ("rjg_x", "mm", "((grip_front_x - grip_depth + hole_d_bolt / 2) + (grip_front_x - grip_lean * grip_length - rj_cbore_d / 2)) / 2", "[demo] derived: bolt line, midway between the grip's back at its top and its front at its base"),
    ("rjg_nut_y0", "mm", "rear_tongue_y + rear_tongue_height / 2 + fit_snug + 2.5 mm", "[demo] derived: underside of the captive nut, 2.5 mm of main body above the socket roof"),
    ("rjg_pillar_top", "mm", "rear_tongue_y - rear_tongue_height / 2 + (rjg_x - act_pillar_d / 2 - rear_split + 1 mm) * tan(dt_taper) - fit_snug", "[demo] derived: the socket floor at the pillar's rear edge (the tapered socket rises toward its tip)"),
    ("rjg_pillar_len", "mm", "73 mm", "[demo] grip-bolt pillar, aluminium tube 10 x 1.5 cut to a whole 73 mm (Darren 2026-11-30: no odd sizes on bought parts), from the grip-base seat up to the dovetail tail"),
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
]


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


class Builder:
    def __init__(self, design):
        self.d = design
        self.root = design.rootComponent
        self.um = design.unitsManager
        self.problems = []
        self.notes = []          # soft results: reported, but do not fail the build

    # ---------------------------------------------------------------- helpers
    def ev(self, expr):
        v = self.um.evaluateExpression(expr, "mm")
        if v == -1 and not self.um.isValidExpression(expr, "mm"):
            raise ValueError(f"bad expression: {expr}")
        return v  # cm

    def vi(self, expr):
        return adsk.core.ValueInput.createByString(expr)

    def sketch(self, name, plane=None):
        sk = self.root.sketches.add(plane or self.root.xYConstructionPlane)
        sk.name = name
        sk.isComputeDeferred = True
        a = sk.sketchPoints.add(adsk.core.Point3D.create(-DATUM / 10, -DATUM / 10, 0))
        a.isFixed = True
        sk._datum = a
        return sk

    def pt(self, sk, ex, ey):
        try:
            return self._pt(sk, ex, ey)
        except Exception as e:
            raise RuntimeError(f"sketch {sk.name}: point ({ex}, {ey}): {e}") from None

    def _pt(self, sk, ex, ey):
        x, y = self.ev(ex), self.ev(ey)
        # Place each point slightly off its target (the dimensions then pull it exact), so
        # Fusion infers no alignment constraints with earlier points at the same X or Y.
        self._n = getattr(self, "_n", 0) + 1
        j = 0.0007 * (self._n % 7 + 1)
        p = sk.sketchPoints.add(adsk.core.Point3D.create(x + j, y - j, 0))
        dims = sk.sketchDimensions
        O = adsk.fusion.DimensionOrientations
        dh = dims.addDistanceDimension(sk._datum, p, O.HorizontalDimensionOrientation,
                                       adsk.core.Point3D.create((x - DATUM / 10) / 2, -DATUM / 10 - 2, 0))
        dh.parameter.expression = f"({ex}) + {DATUM:g} mm"
        dv = dims.addDistanceDimension(sk._datum, p, O.VerticalDimensionOrientation,
                                       adsk.core.Point3D.create(-DATUM / 10 - 2, (y - DATUM / 10) / 2, 0))
        dv.parameter.expression = f"({ey}) + {DATUM:g} mm"
        return p

    def poly(self, sk, pts, closed=True, arcs=None):
        """pts: list of (x_expr, y_expr). arcs: {i: radius_expr} makes segment i -> i+1 an arc
        bulging toward +normal of the chord (as part.py's _arc_mid with inward=1)."""
        arcs = arcs or {}
        sps = [self.pt(sk, *p) for p in pts]
        n = len(sps)
        lines = sk.sketchCurves.sketchLines
        for i in range(n if closed else n - 1):
            a, b = sps[i], sps[(i + 1) % n]
            if i in arcs:
                rexpr, way = arcs[i] if isinstance(arcs[i], tuple) else (arcs[i], 1)     # way -1 bulges the other side
                r = self.ev(rexpr)
                ax, ay, bx, by = a.geometry.x, a.geometry.y, b.geometry.x, b.geometry.y
                cx, cy = (ax + bx) / 2, (ay + by) / 2
                ch = math.hypot(bx - ax, by - ay)
                s = r - math.sqrt(max(r * r - (ch / 2) ** 2, 0))
                nx, ny = (by - ay) / ch, -(bx - ax) / ch
                mid = adsk.core.Point3D.create(cx + way * s * nx, cy + way * s * ny, 0)
                arc = sk.sketchCurves.sketchArcs.addByThreePoints(a, mid, b)
                d = sk.sketchDimensions.addRadialDimension(arc, mid)
                d.parameter.expression = rexpr
            else:
                lines.addByTwoPoints(a, b)
        return sps

    def away(self, a, b, c):
        """Bulge sign for poly(): +1 or -1 so the arc from a to b bulges away from the centre c (model numbers)."""
        ax, ay, bx, by = self.ev(a[0]), self.ev(a[1]), self.ev(b[0]), self.ev(b[1])
        nx, ny = by - ay, -(bx - ax)
        return 1 if nx * ((ax + bx) / 2 - c[0]) + ny * ((ay + by) / 2 - c[1]) > 0 else -1

    def rect(self, sk, x0, x1, y0, y1):
        return self.poly(sk, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)])

    def circle(self, sk, cx, cy, d_expr):
        c = self.pt(sk, cx, cy)
        circ = sk.sketchCurves.sketchCircles.addByCenterRadius(c, self.ev(d_expr) / 2)
        dd = sk.sketchDimensions.addDiameterDimension(
            circ, adsk.core.Point3D.create(c.geometry.x + 1, c.geometry.y + 1, 0))
        dd.parameter.expression = d_expr
        return circ

    def done(self, sk):
        sk.isComputeDeferred = False
        return sk

    def profiles(self, sk):
        return [sk.profiles.item(i) for i in range(sk.profiles.count)]

    def offset_plane(self, name, expr, base=None):
        inp = self.root.constructionPlanes.createInput()
        inp.setByOffset(base or self.root.xYConstructionPlane, self.vi(expr))
        pl = self.root.constructionPlanes.add(inp)
        pl.name = name
        return pl

    def yz_sketch(self, name, x_expr):
        pl = self.offset_plane(f"{name}_plane", x_expr, self.root.yZConstructionPlane)
        return self.sketch(name, pl)          # sketch x = -Z, sketch y = Y, normal +X

    def extrude(self, occ, profiles, op, *, sym=None, dist=None, start=None, name=None, bodies=None, taper=None):
        comp = occ.component
        ext = comp.features.extrudeFeatures
        if isinstance(profiles, list):
            col = adsk.core.ObjectCollection.create()
            for p in profiles:
                col.add(p)
            profiles = col
        inp = ext.createInput(profiles, op)
        inp.creationOccurrence = occ
        if op != adsk.fusion.FeatureOperations.NewBodyFeatureOperation:
            # Name the target explicitly: target detection from a root-sketch profile is not
            # reliable for every component.
            inp.participantBodies = [b.createForAssemblyContext(occ) for b in (bodies or comp.bRepBodies)]
        if sym:
            inp.setSymmetricExtent(self.vi(sym), True)
        else:
            if start:
                inp.startExtent = adsk.fusion.OffsetStartDefinition.create(self.vi(start))
            ext_def = adsk.fusion.DistanceExtentDefinition.create(self.vi(dist))
            if taper:
                inp.setOneSideExtent(ext_def, adsk.fusion.ExtentDirections.PositiveExtentDirection, self.vi(taper))
            else:
                inp.setOneSideExtent(ext_def, adsk.fusion.ExtentDirections.PositiveExtentDirection)
        try:
            f = ext.add(inp)
        except Exception as e:
            bb = [(b.name, [round(v * 10) for v in (b.boundingBox.minPoint.x, b.boundingBox.maxPoint.x,
                                                     b.boundingBox.minPoint.y, b.boundingBox.maxPoint.y)])
                  for b in comp.bRepBodies]
            raise RuntimeError(f"{name} in {comp.name} failed: {e}; bodies {bb}") from None
        if name:
            f.name = name
        return f

    def combine(self, target, tools, op, name, keep=True):
        """target, tools: (occurrence, body) pairs. The feature lives in the root component."""
        col = adsk.core.ObjectCollection.create()
        for occ, b in tools:
            col.add(b.createForAssemblyContext(occ))
        feats = self.root.features.combineFeatures
        inp = feats.createInput(target[1].createForAssemblyContext(target[0]), col)
        inp.operation = op
        inp.isKeepToolBodies = keep
        f = feats.add(inp)
        f.name = name
        return f

    # ---- edge finders and rounding
    @staticmethod
    def sharp(e):
        if e.faces.count != 2:
            return False
        ok, t0, t1 = e.evaluator.getParameterExtents()
        ok, p = e.evaluator.getPointAtParameter((t0 + t1) / 2)
        ok1, n1 = e.faces.item(0).evaluator.getNormalAtPoint(p)
        ok2, n2 = e.faces.item(1).evaluator.getNormalAtPoint(p)
        return ok1 and ok2 and n1.angleTo(n2) > 0.08

    @staticmethod
    def z_edge(e):
        g = e.geometry
        if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
            return None
        a, b = g.startPoint, g.endPoint
        if abs(a.x - b.x) < 1e-4 and abs(a.y - b.y) < 1e-4 and abs(a.z - b.z) > 0.05:
            return a.x, a.y
        return None

    def fillet(self, comp, sets, name, chain=False):
        """sets: list of (edges, radius_expr). A failure is reported, not raised, so one bad
        round does not hide the rest of the model."""
        fil = comp.features.filletFeatures
        inp = fil.createInput()
        n = 0
        for edges, r in sets:
            col = adsk.core.ObjectCollection.create()
            for e in edges:
                col.add(e)
            n += col.count
            if col.count:
                try:
                    inp.edgeSetInputs.addConstantRadiusEdgeSet(col, self.vi(r), chain)
                except AttributeError:
                    inp.addConstantRadiusEdgeSet(col, self.vi(r), chain)
        if not n:
            self.problems.append(f"{name}: no edges found")
            return None
        try:
            f = fil.add(inp)
            f.name = name
            return f
        except Exception as e:
            self.problems.append(f"{name}: {str(e).splitlines()[0][:120]}")
            return None

    def corners(self, occ, pts, label, body=None):
        """Round profile corners: the edge along Z at each (x, y) gets its own radius parameter."""
        comp = occ.component
        for i, (x, y, r) in enumerate(pts):
            b = body or comp.bRepBodies.item(0)
            cx, cy = self.ev(x), self.ev(y)
            edges = []
            for e in b.edges:
                xy = self.z_edge(e)
                if xy and abs(xy[0] - cx) < 0.03 and abs(xy[1] - cy) < 0.03:
                    edges.append(e)
            self.fillet(comp, [(edges, r)], f"{label}_corner_{i}")

    def round_faces(self, occ, half, r, name, zc="0 mm", facets=False, skip_x=(), skip_y=(), body=None, skip=None,
                    half_max=None, chain=False):
        """Round the sharp edges of the side faces (normal along Z) that sit `half` from the
        centre plane zc. facets=True also takes the inclined belly-facet faces."""
        comp = occ.component
        b = body or comp.bRepBodies.item(0)
        zc_v, half_v = self.ev(zc), self.ev(half)
        skips = [self.ev(s) for s in skip_x]
        skips_y = [self.ev(s) for s in skip_y]
        picked = {}
        for f in b.faces:
            g = f.geometry
            if g.surfaceType != adsk.core.SurfaceTypes.PlaneSurfaceType:
                ok, n = f.evaluator.getNormalAtPoint(f.pointOnFace)
                if not (facets and ok and 0.2 < abs(n.z) < 0.95):
                    continue
            elif facets and 0.2 < abs(g.normal.z) < 0.95:
                pass
            elif half_max:      # side faces that lean (a taper): anywhere between half and half_max from the centre
                off = abs(f.pointOnFace.z - zc_v)
                if not (abs(g.normal.z) > 0.9 and half_v - 0.01 <= off <= self.ev(half_max) + 0.01):
                    continue
            elif not (abs(g.normal.z) > 0.99 and abs(abs(f.pointOnFace.z - zc_v) - half_v) < 0.01):
                continue
            for e in f.edges:
                if e.tempId in picked or not self.sharp(e):
                    continue
                if half_max and self.side_like(e):
                    continue          # a top-view kink between two sides: round_kinks handles it
                if skip and skip(e):
                    continue
                ys = (e.startVertex.geometry.y, e.endVertex.geometry.y)
                if any(abs(ys[0] - s) < 0.01 and abs(ys[1] - s) < 0.01 for s in skips_y):
                    continue          # the junction with the body underside stays square
                xs = (e.startVertex.geometry.x, e.endVertex.geometry.x)
                if any(abs(xs[0] - s) < 0.06 and abs(xs[1] - s) < 0.06 for s in skips):
                    continue          # an edge lying in a joint face: leave the seam square
                picked[e.tempId] = e
        mids = [self.mid(e) for e in picked.values()]
        n_before = len(self.problems)
        f = self.fillet(comp, [(list(picked.values()), r)], name, chain=chain)
        if f is None and len(mids) > 1:
            # The set would not round as one feature: split it in halves until each part rounds, so a single
            # awkward edge does not leave the whole part square, and report the ones that fail. Edges are found
            # again by a point on them (a neighbour's round trims an edge but keeps its middle on it).
            del self.problems[n_before:]
            bad = self.fillet_split(comp, mids, r, name)
            if bad:                                  # those that will not take the round get a half or a quarter
                for frac in ("2", "4"):
                    pts = [p for p in mids if "(%.0f, %.0f, %.0f)" % (p.x * 10, p.y * 10, p.z * 10) in bad]
                    still = self.fillet_split(comp, pts, f"({r}) / {frac}", f"{name}_{frac}")
                    if len(still) < len(bad):
                        self.notes.append(f"{name}: {len(bad) - len(still)} edges took 1/{frac} of the round")
                    bad = still
                    if not bad:
                        break
            if bad:
                self.problems.append(f"{name}: {len(bad)} of {len(mids)} edges left square at " + " ".join(bad))
        return f

    def edges_at(self, comp, pts):
        """The sharp edges of comp's bodies that pass through the given points."""
        def on_edge(e, p):
            ev = e.evaluator
            ok, t = ev.getParameterAtPoint(p)
            if not ok:
                return False
            ok, t0, t1 = ev.getParameterExtents()
            if not (min(t0, t1) - 1e-6 <= t <= max(t0, t1) + 1e-6):
                return False
            ok, q = ev.getPointAtParameter(t)
            return ok and q.distanceTo(p) < 0.002

        out = []
        for p in pts:
            for b in comp.bRepBodies:
                hit = None
                for e in b.edges:
                    bb = e.boundingBox
                    if not (bb.minPoint.x - 0.01 <= p.x <= bb.maxPoint.x + 0.01 and bb.minPoint.y - 0.01 <= p.y <= bb.maxPoint.y + 0.01
                            and bb.minPoint.z - 0.01 <= p.z <= bb.maxPoint.z + 0.01):
                        continue
                    if self.sharp(e) and on_edge(e, p):
                        hit = e
                        break
                if hit:
                    out.append(hit)
                    break
        return out

    def fillet_split(self, comp, pts, r, name, depth=0):
        """Round the edges through pts, halving the set on failure. Returns the points of edges left square."""
        edges = self.edges_at(comp, pts)
        if not edges:
            return []           # no sharp edge passes through these points any more: a chain round took them
        k = len(self.problems)
        if self.fillet(comp, [(edges, r)], f"{name}_{depth}_{len(pts)}", chain=True) is not None:
            return []
        del self.problems[k:]
        if len(pts) == 1:       # a lone edge whose tangent chain will not round may still round on its own
            if self.fillet(comp, [(edges, r)], f"{name}_{depth}_1_solo") is not None:
                return []
            del self.problems[k:]
        if len(pts) == 1:
            return ["(%.0f, %.0f, %.0f)" % (pts[0].x * 10, pts[0].y * 10, pts[0].z * 10)]
        h = len(pts) // 2
        return self.fillet_split(comp, pts[:h], r, name, depth + 1) + self.fillet_split(comp, pts[h:], r, name, depth + 1)

    def side_like(self, e):
        """Both faces at this edge face sideways (normal along Z): a kink in the outline seen from above."""
        if e.faces.count != 2:
            return False
        p = self.mid(e)
        for f in e.faces:
            ok, n = f.evaluator.getNormalAtPoint(p)
            if not (ok and abs(n.z) > 0.9):
                return False
        return True

    def joint_grade_round(self, occ, name="rear_joint_round"):
        """r52 joint flow: the rear stock's side edges between the rear joint and the end of the butt taper take
        body_round at the joint (the main body's round, so the edge runs on across the seam) and ease linearly to
        butt_round where the taper reaches butt_w. Each edge's radius at its two ends follows its x, so neighbouring
        edges agree at every vertex, and the later butt_round chain carries on from the same radius. If Fusion will
        not take it, the rear stock keeps the uniform butt_round (as r51) and the note says so."""
        comp = occ.component
        b = comp.bRepBodies.item(0)
        R, r = self.ev("body_round"), self.ev("butt_round")
        xs, xl, xf = self.ev("rear_split"), self.ev("rear_split - butt_flare_land"), self.ev("butt_flare_x")
        half = (self.ev("body_width") - self.ev("butt_w")) / 2
        t = self.ev("kink_r") * math.tan(math.atan(half / (xl - xf)) / 2)      # kink-round tangent length
        xa, xb, x_end = xl - t, xf + t, xf - t - 0.01

        def rad(x):
            if x >= xa:
                return R
            if x <= xb:
                return r
            return r + (R - r) * (x - xb) / (xa - xb)

        def sideways(f, p):
            ok, n = f.evaluator.getNormalAtPoint(p)
            return ok and abs(n.z) > 0.9

        const, var = {}, []
        for e in b.edges:
            if e.faces.count != 2 or not self.sharp(e):
                continue
            a, c = e.startVertex.geometry.x, e.endVertex.geometry.x
            if min(a, c) < x_end or (abs(a - xs) < 0.06 and abs(c - xs) < 0.06):
                continue
            p = self.mid(e)
            s1, s2 = (sideways(f, p) for f in e.faces)
            if s1 == s2:                     # need one side face and one top / bottom face
                continue
            ra, rc = rad(a), rad(c)
            if abs(ra - rc) < 0.005:
                const.setdefault(round(ra, 3), []).append(e)
            else:
                var.append((e, ra, rc))
        if not const and not var:
            self.notes.append(f"{name}: no edges found")
            return None
        fil = comp.features.filletFeatures
        inp = fil.createInput()
        for rv, edges in const.items():
            col = adsk.core.ObjectCollection.create()
            for e in edges:
                col.add(e)
            inp.edgeSetInputs.addConstantRadiusEdgeSet(col, adsk.core.ValueInput.createByReal(rv), False)
        for e, ra, rc in var:
            col = adsk.core.ObjectCollection.create()
            col.add(e)
            v0, v1 = adsk.core.ValueInput.createByReal(ra), adsk.core.ValueInput.createByReal(rc)
            try:
                inp.edgeSetInputs.addVariableRadiusEdgeSet(col, v0, v1, False)
            except (AttributeError, TypeError):
                inp.addVariableRadiusEdgeSet(col, v0, v1, [], [], False)
        try:
            f = fil.add(inp)
            f.name = name
            self.notes.append(f"{name}: {sum(len(v) for v in const.values())} constant + {len(var)} graded edges")
            return f
        except Exception as ex:
            self.notes.append(f"{name}: not taken, rear stock keeps butt_round ({str(ex).splitlines()[0][:90]})")
            return None

    def round_kinks(self, occ, r, name, body=None):
        """Round the top-view kinks of a part's sides (where a flat side meets a taper) with a large radius first, so
        the edge rounds that follow run over smooth sides."""
        b = body or occ.component.bRepBodies.item(0)
        picked = [e for e in b.edges if self.sharp(e) and self.side_like(e)]
        if not picked:
            return None
        pts = [self.mid(e) for e in picked]
        for r_ in (r, f"({r}) / 4", "3 mm"):        # a kink that will not take the large round gets a smaller one
            left = self.fillet_split(occ.component, pts, r_, name)
            if not left:
                return True
            pts = [p for p in pts if "(%.0f, %.0f, %.0f)" % (p.x * 10, p.y * 10, p.z * 10) in left]
        self.notes.append(f"{name}: kinks left sharp at " + " ".join(left))
        return None

    @staticmethod
    def mid(e):
        ok, t0, t1 = e.evaluator.getParameterExtents()
        ok, p = e.evaluator.getPointAtParameter((t0 + t1) / 2)
        return p

    def fillet_y_edges(self, occ, feature, r, name):
        """Round the vertical inside corners of a pocket or opening that a cut feature made."""
        picked = {}
        for f in feature.faces:
            for e in f.edges:
                g = e.geometry
                if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not self.sharp(e):
                    continue
                a, b = g.startPoint, g.endPoint
                if abs(a.x - b.x) < 1e-4 and abs(a.z - b.z) < 1e-4 and abs(a.y - b.y) > 0.05:
                    picked[e.tempId] = e
        return self.fillet(occ.component, [(list(picked.values()), r)], name)

    def round_rear_face(self, occ, x_expr, half_expr, r, name, body=None):
        """Round a part's rear face as seen from above or below: fillet its two vertical edges at x, +/- half."""
        b = body or occ.component.bRepBodies.item(0)
        x, half = self.ev(x_expr), self.ev(half_expr)
        picked = []
        for e in b.edges:
            g = e.geometry
            if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType:
                continue
            a, c = g.startPoint, g.endPoint
            if (abs(a.x - c.x) < 1e-4 and abs(a.z - c.z) < 1e-4 and abs(a.y - c.y) > 0.05
                    and abs(a.x - x) < 0.01 and abs(abs(a.z) - half) < 0.01 and self.sharp(e)):
                picked.append(e)
        return self.fillet(occ.component, [(picked, r)], name)

    def fillet_z_edges(self, occ, feature, r, name):
        """Round the corners (edges along Z) that a cut feature made: geometric windows with soft corners."""
        picked = {}
        for f in feature.faces:
            for e in f.edges:
                if self.z_edge(e) and self.sharp(e):
                    picked[e.tempId] = e
        return self.fillet(occ.component, [(list(picked.values()), r)], name)

    def belly(self, occ, label, ys=("-forend_depth", "-forend_fore_depth"), w="belly_w", h="belly_h"):
        """Facet the two bottom edges at height ys (w off the bottom face, h off the side face)."""
        comp = occ.component
        cf = comp.features.chamferFeatures
        ys, zh = [self.ev(y) for y in ys], self.ev("body_width / 2")
        for sign in (1, -1):
            for flipped in (False, True):
                edge = None       # the longest straight underside edge; the chamfer follows its tangent chain
                for e in comp.bRepBodies.item(0).edges:
                    g = e.geometry
                    if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or e.length < 2:
                        continue
                    a, b = g.startPoint, g.endPoint
                    if any(all(abs(p.y - y) < 1e-3 and abs(p.z - sign * zh) < 1e-3 for p in (a, b)) for y in ys):
                        if edge is None or e.length > edge.length:
                            edge = e
                if edge is None:
                    self.problems.append(f"{label}_belly: bottom edge not found (side {sign})")
                    break
                col = adsk.core.ObjectCollection.create()
                col.add(edge)
                inp = cf.createInput2()
                inp.chamferEdgeSets.addTwoDistancesChamferEdgeSet(col, self.vi(w), self.vi(h), flipped, True)
                try:
                    f = cf.add(inp)
                except Exception as e:
                    self.problems.append(f"{label}_belly: {str(e).splitlines()[0][:120]}")
                    break
                n = next(fc.geometry.normal for fc in f.faces
                         if fc.geometry.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType)
                if (abs(n.y) > abs(n.z)) == (self.ev(w) > self.ev(h)):   # w lies on the bottom face: correct way round
                    f.name = f"{label}_belly_{'p' if sign > 0 else 'n'}"
                    break
                f.deleteMe()

    # ---------------------------------------------------------------- build
    def params(self):
        up = self.d.userParameters
        # action parameters normally come from the loader; add any that an older load did not create
        here = os.path.dirname(os.path.abspath(__file__))
        if here not in sys.path:
            sys.path.insert(0, here)
        import importlib
        import stock_params
        stock_params = importlib.reload(stock_params)   # Fusion keeps modules loaded between runs
        for row in stock_params.REGISTRY:
            if row.group == "action" and up.itemByName(row.name) is None:
                up.add(row.name, self.vi(row.default), row.unit, f"[fit] {row.note} (placeholder)")
        # apply the preset of the selected action, so a preset edit shows without re-running the loader
        code = round(up.itemByName("action_type").value)
        for a in stock_params.ACTIONS.values():
            if a["code"] == code:
                for name, expr in a["values"].items():
                    q = up.itemByName(name)
                    if q is not None and not q.comment.startswith("[manual]"):
                        q.expression = expr
        for name, unit, expr, comment in DEMO_PARAMS:
            p = up.itemByName(name)
            if p is None:
                up.add(name, self.vi(expr), unit, comment)
            elif not p.comment.startswith("[manual]") or comment.startswith("[manual]") or p.comment.startswith(comment[:8]):
                p.expression, p.comment = expr, comment
        left = [n for n in OBSOLETE_PARAMS if up.itemByName(n) is not None]   # left behind by earlier versions
        for _ in range(6):                    # a name another obsolete one still refers to goes on a later pass
            keep = []
            for name in left:
                q = up.itemByName(name)
                try:
                    if not q.deleteMe():
                        keep.append(name)
                except Exception:
                    keep.append(name)
            if not keep or len(keep) == len(left):
                left = keep
                break
            left = keep
        self.stale = left

    def clear(self):
        tl = self.d.timeline
        for i in range(tl.count - 1, -1, -1):
            e = tl.item(i).entity
            if e is not None:
                e.deleteMe()
        for i in range(self.root.occurrences.count - 1, -1, -1):
            self.root.occurrences.item(i).deleteMe()

    def build(self):
        NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
        JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
        CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
        self.clear()
        self.params()
        root = self.root

        occs = {}
        for key, label in (("rear", "rear_stock"), ("main", "main_body"), ("fore", "forestock"),
                           ("action", "action_cradle"), ("block", "lower_unit"), ("hstop", "hand_stop"),
                           ("ccover", "bungee_clamp"),
                           ("rear_alt", f"rear_stock_{BUTT_TYPES[_BUTT_ALT]['label']}")):
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            occ.component.name = label
            occs[key] = occ
        rear, main, fore = occs["rear"], occs["main"], occs["fore"]
        # r58: both butts are built; every rear-stock feature runs on each. rear = the visible one (BUTT_TYPE).
        rears = ((rear, BUTT_TYPE), (occs["rear_alt"], _BUTT_ALT))

        def xz_sketch(name, y_expr):
            """Sketch on a plane parallel to XZ at height y. Returns the sketch, a function that maps a model X
            expression to the sketch's first axis, and +1 / -1 for whether a positive extrude goes down. The
            sketch's _fz maps a model Z expression to its second axis."""
            y = self.ev(y_expr)
            pl = self.offset_plane(f"{name}_plane", y_expr, root.xZConstructionPlane)
            if abs(pl.geometry.origin.y - y) > 0.01:
                pl.deleteMe()
                pl = self.offset_plane(f"{name}_plane", f"-({y_expr})", root.xZConstructionPlane)
            sk = self.sketch(name, pl)
            q = sk.modelToSketchSpace(adsk.core.Point3D.create(1, y, 1))
            down = -1 if sk.xDirection.crossProduct(sk.yDirection).y > 0 else 1
            sk._fz = (lambda z: z) if q.y > 0 else (lambda z: f"-({z})")
            return sk, (lambda x: x if q.x > 0 else f"-({x})"), down

        def up(down, e):
            """Extrude distance expression that goes up (+Y) from an xz_sketch."""
            return f"-({e})" if down > 0 else f"({e})"

        def body(key, i=0):
            return occs[key].component.bRepBodies.item(i)

        def last(key):
            c = occs[key].component
            return c.bRepBodies.item(c.bRepBodies.count - 1)

        # ---- skeleton: side outline + split lines (one sketch, three regions)
        fd, ffd = "-forend_depth", "-forend_fore_depth"
        L = "lop_heel"                                # lop runs to the plate centre; the concave plate's ends sit behind it
        heel_y = "(-buttplate_drop + buttplate_length / 2)"
        th_top = f"{heel_y} + top_hook_rise + top_hook_t"
        sk = self.sketch("skeleton_outline")
        P = [
            (f"-{L}", heel_y),                                                     # 0 heel: top end of the butt plate
            (f"-{L} - top_hook_reach", f"{heel_y} + top_hook_rise"),               # 1 top hook tip, underside (#25)
            (f"-{L} - top_hook_reach", th_top),                                    # 2 top hook nose, top
            (f"-{L} + top_hook_root", th_top),                                     # 3 top hook top, front end
            (f"-{L} + top_hook_root + top_hook_fall", "comb_top"),                 # 4 the comb starts
            (f"-{L} + comb_length", "comb_top"),                                   # 5 comb front (riser top)
            ("bolt_clear_x", "wrist_top"),                                         # 6 rear end of the bolt flat
            ("action_rear", "wrist_top"),                                          # 7 bolt flat runs to the action's rear
            ("action_rear + wrist_step", "stock_top_y"),                           # 8 ramp up beside the action
            ("forend_tip", "stock_top_y"),                                         # 9 nose top
            ("forend_tip - tip_rake", "-tip_depth"),                               # 10 nose bottom
            ("tip_sweep_x", ffd),                                                  # 11 underside turns up
            ("belly_x1", ffd),                                                     # 12 drop-belly ramp, front
            ("belly_x0", fd),                                                      # 13 drop-belly ramp, rear
            ("rel_front_x + belly_ramp", fd),                                      # 14 ramp down from the wrist to the belly
            ("rel_front_x", "finger_hole_y1"),                                     # 15 guard opening, top front
            (f"{gb('wrist_under_y')} - wrist_ramp", "wrist_under_y"),              # 16 behind the grip
            ("wrist_heel_x", "wrist_heel_y"),                                      # 17
            (f"-{L} + hook_thickness", "hook_tip_y - tip_round"),                  # 18
            (f"-{L} - hook_reach", "hook_tip_y - hook_tip_t"),                     # 19 bottom hook nose, bottom
            (f"-{L} - hook_reach", "hook_tip_y"),                                  # 20 bottom hook tip
            (f"-{L}", "butt_bot_y"),                                               # 21 toe
        ]
        self.poly(sk, P, arcs={0: "top_hook_radius", 20: "hook_radius", 21: "buttplate_curve_radius"})
        for xs in ("rear_split", "front_split"):
            self.poly(sk, [(xs, "sight_line_above_bore + 60 mm"), (xs, "-ibu_depth_max - 60 mm")], closed=False)
        self.done(sk)
        regions = sorted(self.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)
        assert len(regions) == 3, f"expected 3 outline regions, got {len(regions)}"
        rear_pr, main_pr, fore_pr = regions
        # swept fork (r58): the same outline with the underside from the wrist heel replaced by the level core line and
        # the lower arm's arc into the hook root; only its rear region is used
        A = ("fork_core_x", "fork_core_y")
        fork_c = (self.ev("fork_cx"), self.ev("fork_cy"))
        sk = self.sketch("fork_outline")
        PF = P[:18] + [A] + P[18:]
        self.poly(sk, PF, arcs={0: "top_hook_radius", 18: ("fork_arm_r", self.away(PF[18], PF[19], fork_c)),
                                21: "hook_radius", 22: "buttplate_curve_radius"})
        self.poly(sk, [("rear_split", "sight_line_above_bore + 60 mm"), ("rear_split", "-ibu_depth_max - 60 mm")], closed=False)
        self.done(sk)
        fork_pr = min(self.profiles(sk), key=lambda pr: pr.boundingBox.minPoint.x)

        for occ, kind in rears:
            self.extrude(occ, fork_pr if kind == 2 else rear_pr, NEW, sym="body_width", name="rear_blank")
        # top view of the butt (#36): main-body width at the joint, narrowing to butt_w; the plate flange is added below
        sk, fx, down = xz_sketch("butt_flare", "sight_line_above_bore + 40 mm")
        far = f"-{L} - hook_reach - 20 mm"
        for op in ("+", "-"):
            out = f"0 mm {op} (body_width / 2 + 2 mm)"
            self.poly(sk, [(fx("rear_split"), sk._fz(out)), (fx("rear_split"), sk._fz(f"0 mm {op} body_width / 2")),
                           (fx("rear_split - butt_flare_land"), sk._fz(f"0 mm {op} body_width / 2")),
                           (fx("butt_flare_x"), sk._fz(f"cast_z {op} butt_w / 2")), (fx(far), sk._fz(f"cast_z {op} butt_w / 2")),
                           (fx(far), sk._fz(out))])
        self.done(sk)
        depth = "sight_line_above_bore + ibu_depth_max + 120 mm"
        for occ, _ in rears:
            self.extrude(occ, self.profiles(sk), CUT, dist=depth if down > 0 else f"-({depth})", name="butt_flare")
        # bottom hook (#25): behind the plate it tapers from the butt width to hook_tip_w at its tip
        sk, fx, down = xz_sketch("hook_taper", "butt_bot_y")
        for op in ("+", "-"):
            out = f"cast_z {op} (plate_w / 2 + 5 mm)"
            self.poly(sk, [(fx(f"-{L}"), sk._fz(f"cast_z {op} butt_w / 2")), (fx(f"-{L} - hook_reach"), sk._fz(f"cast_z {op} hook_tip_w / 2")),
                           (fx(far), sk._fz(f"cast_z {op} hook_tip_w / 2")), (fx(far), sk._fz(out)), (fx(f"-{L}"), sk._fz(out))])
        self.done(sk)
        for occ, _ in rears:
            self.extrude(occ, self.profiles(sk), CUT, dist="80 mm" if down > 0 else "-80 mm", name="hook_taper")
        self.extrude(main, main_pr, NEW, sym="body_width", name="main_blank")
        self.extrude(fore, fore_pr, NEW, sym="body_width", name="fore_blank")

        # ---- flowing profile: each outline corner gets its own radius (convex ones >= the edge round)
        for occ, _ in rears:       # the fork's core-to-arm point is tangent: no corner there
            self.corners(occ, [(*P[0], "tip_round"), (*P[1], "hook_round"), (*P[2], "hook_round"), (*P[3], "heel_sweep_r"),
                               (*P[4], "heel_sweep_r"), (*P[5], "comb_front_r"), (*P[6], "comb_front_r"),
                               (*P[17], "wrist_heel_r"), (*P[18], "hook_sweep_r"), (*P[19], "hook_round"), (*P[20], "hook_round"),
                               (*P[21], "hook_round")], "rear")
        # butt plate flange (#36): a band plate_flange deep that follows the plate curve, plate_w wide, bevelled back to
        # the butt width, so the shoulder bears on a 40 mm plate while the butt and struts stay 25
        sk = self.sketch("plate_flange")
        tf = f"-{L} + plate_flange"
        self.poly(sk, [(f"-{L}", "butt_bot_y"), (f"-{L}", heel_y), (tf, heel_y), (tf, "butt_bot_y")],
                  arcs={0: "buttplate_curve_radius", 2: ("buttplate_curve_radius", -1)})
        self.done(sk)
        for occ, _ in rears:
            self.extrude(occ, sk.profiles.item(0), JOIN, sym="plate_w", name="plate_flange")
            zf, xf_ = self.ev("cast_z + plate_w / 2"), self.ev(f"-{L}")
            front_e = [e for e in occ.component.bRepBodies.item(0).edges
                       if all(abs(abs(v.geometry.z - self.ev("cast_z")) - self.ev("plate_w / 2")) < 1e-3 for v in (e.startVertex, e.endVertex))
                       and self.mid(e).x > xf_ + self.ev("butt_sagitta + plate_flange / 2") and not self.z_edge(e)]
            if front_e:
                cf = occ.component.features.chamferFeatures
                col = adsk.core.ObjectCollection.create()
                for e in front_e:
                    col.add(e)
                inp = cf.createInput2()
                inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(col, self.vi("plate_w / 2 - butt_w / 2 - 0.5 mm"), False)
                try:
                    cf.add(inp).name = "plate_flange_bevel"
                except Exception as e:
                    self.notes.append(f"plate_flange_bevel: {str(e).splitlines()[0][:100]}")
            else:
                self.notes.append("plate_flange_bevel: edges not found")
            self.round_kinks(occ, "kink_r", "rear_kinks")
        self.corners(fore, [(*P[9], "tip_round"), (*P[10], "tip_round + body_round"),
                            (*P[12], "belly_sweep_r"), (*P[13], "belly_sweep_r")], "fore")

        # ---- faceted belly under the forend, then the side rounds
        self.belly(main, "main")
        self.belly(fore, "fore")

        for occ, _ in rears:
            self.joint_grade_round(occ)
            self.round_faces(occ, "hook_tip_w / 2", "butt_round", "rear_round", zc="cast_z", skip_x=("rear_split",),
                             half_max="body_width / 2 + comb_cast", chain=True)
        self.round_faces(main, "body_width / 2", "body_round", "main_round", facets=True, skip_x=("rear_split", "front_split"))
        self.round_faces(fore, "body_width / 2", "body_round", "fore_round", facets=True, skip_x=("front_split",))

        # ---- hand stop: its own component, nested under the forend at the fitted position and joined to the forestock
        # before printing (FUSE_HANDSTOP), like the lower unit and the action cradle (Darren 2026-11-30: no tenon, no
        # screws, no inserts). r59: the old clamp plate is part of it; the sling slot, grommet channel, sling bolt
        # recess and captive nut slot are cut into it further down.
        hs = occs["hstop"]
        hp = "handstop_position"
        sk = self.sketch("hand_stop")
        hs_top, hs_bot = f"{ffd} + belly_h + 2 mm", "hs_bot_y"
        self.poly(sk, [(hp, hs_top), (f"{hp} + handstop_length + hs_rake", hs_top), (f"{hp} + handstop_length + hs_rake", ffd),
                       (f"{hp} + handstop_length", hs_bot), (hp, hs_bot)])
        self.done(sk)
        self.extrude(hs, sk.profiles.item(0), NEW, sym="hs_width", name="hand_stop")
        self.corners(hs, [(f"{hp} + handstop_length", hs_bot, "hs_toe_r")], "hand_stop_toe")
        self.round_rear_face(hs, hp, "hs_width / 2", "hs_rear_r", "hand_stop_rear")
        y_hull = self.ev(ffd)       # the edges up against the forend stay square; round the free edges below it
        self.round_faces(hs, "hs_width / 2", "hs_round", "hand_stop_round", skip_y=(hs_top, hs_bot),
                         skip=lambda e: max(e.startVertex.geometry.y, e.endVertex.geometry.y) > y_hull + 0.01)
        self.combine((hs, body("hstop")), [(fore, body("fore"))], CUT, "hand_stop_nest")

        # ---- trigger guard and standing block: ONE rigid component (Darren 2026-11-24), all rigid from r48 (#30).
        # The guard's bottom rail is the top of the block; the trigger opening is compact with rounded corners and a
        # large radius where the rail flows into the grip front. Joined to the main body before printing (FUSE_BLOCK).
        blk = occs["block"]
        gbm, fh0, y1, rf = "-guard_bottom", "finger_hole_y0", "finger_hole_y1", "rel_front_x"
        bh, btop = "-block_height", gbm
        top_e = f"{y1} + 6 mm"                      # the leg's top is buried in the body
        rr, rc = "guard_rear_r", "guard_corner_r"
        sk = self.sketch("trigger_guard")
        rb = "guard_blend_r"
        # DECIDED (Darren 2026-11-25, do not revert): the front leg does not meet the block in an L. A rigid concave
        # sweep runs from the leg's front face down into the block top, tangent to both, and ends at blk_heel_x.
        k = self.ev("blk_front_rake") / self.ev("block_height - forend_depth")      # leg face lean (dx per dy)
        half_a = (math.pi / 2 - math.atan(k)) / 2                                      # half the corner angle
        dt = f"(blk_heel_x - ({lf(gbm)}))"                                             # tangent length from the corner
        sweep_r = f"{dt} * {math.tan(half_a):.6f}"
        y_t = f"{gbm} + {dt} * {1 / math.hypot(1, k):.6f}"                            # tangent point on the leg face
        self.poly(sk, [(f"{rf} - {rc}", top_e), ("guard_front_x", top_e),
                       (lf(y_t), y_t), ("blk_heel_x", gbm),                                        # 2 -> 3: concave sweep into the block top
                       ("blk_rear_x + 6 mm", gbm), ("blk_rear_x + 6 mm", f"{gbm} - {rb}"),
                       ("blk_rear_x", f"{gbm} - {rb}"), (f"blk_rear_x - {rb}", gbm),               # 6 -> 7: rail rolls into the block's rear face
                       (f"{gf(gbm)} - 6 mm", gbm), (f"{gf(f'{fh0} + {rr}')} - 6 mm", f"{fh0} + {rr}"),
                       (gf(f"{fh0} + {rr}"), f"{fh0} + {rr}"), (f"{gf(fh0)} + {rr}", fh0),          # 10 -> 11: rail into grip
                       (f"{rf} - {rc}", fh0), (rf, f"{fh0} + {rc}"),                               # 12 -> 13: opening, front lower corner
                       (rf, f"{y1} - {rc}"), (f"{rf} - {rc}", y1)],                                # 14 -> 15: opening, front upper corner
                  arcs={2: sweep_r, 6: rb, 10: rr, 12: rc, 14: rc})
        self.done(sk)
        self.extrude(blk, sk.profiles.item(0), NEW, sym="guard_width", name="trigger_guard")
        x_heel, x_rear, y_top = self.ev("blk_heel_x"), self.ev("blk_rear_x"), self.ev(gbm)
        x_open = self.ev(rf)

        def in_heel(e):         # edges buried in the block, and the leg-front/sweep edges (rounded after the join)
            a_, b_ = e.startVertex.geometry, e.endVertex.geometry
            if abs(a_.z - b_.z) > 1e-4:
                return False
            if min(a_.x, b_.x) > x_open + 0.05:
                return True
            return (min(a_.x, b_.x) > x_rear - 0.01 and max(a_.x, b_.x) < x_heel + 0.01
                    and max(a_.y, b_.y) < y_top + 0.01)

        self.round_faces(blk, "guard_width / 2", "guard_round", "guard_round", skip_y=(top_e,), skip=in_heel)

        def block_solid(occ, name, width, corner_r, edge_r, skip=None):
            # Fixed mount (top blk_mount_t, block_width wide, flat sides) plus the selected variant below it. Built as
            # one shape so mount and variant are flush; the variant only changes what lies below the mount plane.
            lo = bh
            flare = self.ev("blk_bottom_w - block_width") > 1e-3
            arcs = {3: "blk_scoop_r"}                                                 # finger scoop at the rear
            if self.ev("blk_saddle_sag") > 1e-3:
                arcs[2] = "blk_saddle_r"                                              # concave palm saddle
            sk = self.sketch(name)
            self.poly(sk, [("blk_rear_x", btop), ("blk_front_x", btop), ("blk_front_x - blk_front_rake", lo),
                           ("blk_rear_x + blk_rake", lo)], arcs=arcs)
            self.done(sk)
            self.extrude(occ, sk.profiles.item(0), NEW, sym="blk_bottom_w" if flare else width, name=name)
            b = last("block")
            self.corners(occ, [("blk_front_x - blk_front_rake", lo, corner_r), ("blk_rear_x + blk_rake", lo, corner_r),
                               ("blk_front_x", btop, "block_top_r")], name, body=b)
            if not flare:
                self.round_faces(occ, f"({width}) / 2", edge_r, f"{name}_round", body=b, skip=skip)
                return b
            # flare: above the mount plane the sides stay at block_width; below it they lean out to blk_bottom_w
            ym, yb, yt = "-blk_mount_y", "-block_height - 6 mm", f"{btop} + 6 mm"
            w2, b2 = f"({width}) / 2", "blk_bottom_w / 2"
            z_ext = f"{w2} + ({b2} - {w2}) * (block_height + 6 mm - blk_mount_y) / (block_height - blk_mount_y)"
            sk = self.yz_sketch(f"{name}_flare", "blk_rear_x - 15 mm")              # sketch x = -Z
            for sg in ("1", "-1"):
                self.poly(sk, [(f"{sg} * ({w2})", yt), (f"{sg} * ({w2})", ym), (f"{sg} * ({z_ext})", yb),
                               (f"{sg} * ({b2} + 10 mm)", yb), (f"{sg} * ({b2} + 10 mm)", yt)])
            self.done(sk)
            self.extrude(occ, self.profiles(sk), CUT, dist="block_length + 30 mm", name=f"{name}_flare", bodies=[b])
            ym_v, w2_v = self.ev(ym), self.ev(w2)
            kinks = [e for e in b.edges
                     if all(abs(v.y - ym_v) < 1e-3 and abs(abs(v.z) - w2_v) < 1e-3 for v in (e.startVertex.geometry,
                                                                                             e.endVertex.geometry))
                     and self.sharp(e)]
            self.fillet(occ.component, [(kinks, "blk_flare_r")], f"{name}_flare_round")
            self.round_faces(occ, w2, edge_r, f"{name}_round", body=b, skip=skip, half_max=b2, chain=True)
            return b

        # plate that plugs into the stock underside (the stock gets the matching pocket at the end)
        sk = self.sketch("lower_plug")
        self.rect(sk, "plug_x0", "guard_front_x", y1, f"{y1} + plug_h")
        self.done(sk)
        self.extrude(blk, sk.profiles.item(0), JOIN, sym="plug_w", name="lower_plug")

        def top_edge(e):        # the block's top lies under the guard and sweep: square, so the join leaves no groove
            a_, b_ = e.startVertex.geometry, e.endVertex.geometry
            return abs(a_.y - y_top) < 1e-3 and abs(b_.y - y_top) < 1e-3

        def cut_box(occ, name, x0, x1, y0, y1_, bodies=None):
            sk = self.sketch(name)
            self.rect(sk, x0, x1, y0, y1_)
            self.done(sk)
            return self.extrude(occ, sk.profiles.item(0), CUT, sym="2 * body_width", name=name, bodies=bodies)

        def heel_edge(e):       # under the guard and sweep the top stays square, so the join leaves no groove
            a_, b_ = e.startVertex.geometry, e.endVertex.geometry
            return (abs(a_.y - y_top) < 1e-3 and abs(b_.y - y_top) < 1e-3) or min(a_.x, b_.x) > x_heel - 0.01

        # standing block (#30): rigid throughout, the outside shape the TPU sock had. Built as the heel under the guard
        # (square top) and the front part ahead of the sweep (rounded all round), cut from the same rounded shape so
        # they are flush, then joined.
        heel = block_solid(blk, "block_heel", "block_width", "block_corner_r", "block_round", skip=heel_edge)
        cut_box(blk, "block_heel_front", "blk_heel_x", "blk_front_x + 10 mm", f"{bh} - 5 mm", f"{btop} + 5 mm", [heel])
        front = block_solid(blk, "block_front", "block_width", "block_corner_r", "block_round")
        cut_box(blk, "block_front_rear", "blk_rear_x - 10 mm", "blk_heel_x", f"{bh} - 5 mm", f"{btop} + 5 mm", [front])
        extra = [(blk, blk.component.bRepBodies.item(i)) for i in range(1, blk.component.bRepBodies.count)]
        self.combine((blk, body("block")), extra, JOIN, "lower_unit_join", keep=False)
        # round the leg front and the sweep as one tangent chain on the joined part
        half_w, y_lid = self.ev("guard_width / 2"), self.ev(top_e)
        chain = []
        for e in body("block").edges:
            a_, b_ = e.startVertex.geometry, e.endVertex.geometry
            if not (abs(abs(a_.z) - half_w) < 1e-3 and abs(a_.z - b_.z) < 1e-4 and self.sharp(e)):
                continue
            xs, ys = (a_.x, b_.x), (a_.y, b_.y)
            if (min(xs) > x_open + 0.05 and max(xs) < x_heel + 0.01 and min(ys) > y_top - 0.01
                    and not all(abs(y - y_lid) < 1e-3 for y in ys) and not all(abs(x - x_heel) < 1e-3 for x in xs)):
                chain.append(e)
        self.fillet(blk.component, [(chain, "guard_round")], "guard_sweep_round")

        # ---- action cradle: everything that depends on the action type lives in this one component.
        # The main body only has a pocket of fixed section (cradle_w wide, down to cradle_y).
        act = occs["action"]
        both = (main, act)
        sk = self.sketch("cradle_pocket")
        self.rect(sk, "action_rear", "action_front", "cradle_y", "sight_line_above_bore + 60 mm")
        self.done(sk)
        self.extrude(main, sk.profiles.item(0), CUT, sym="cradle_w", name="cradle_pocket")
        sk = self.sketch("cradle_block")
        self.rect(sk, "action_rear", "action_front", "cradle_y", "stock_top_y")
        self.done(sk)
        self.extrude(act, sk.profiles.item(0), NEW, sym="cradle_w", name="cradle_block")

        sk = self.yz_sketch("receiver_bed", "action_rear")      # half-round bed with straight walls above the bore
        self.poly(sk, [("-act_bed_r", "5 mm"), ("-act_bed_r", "0 mm"), ("act_bed_r", "0 mm"), ("act_bed_r", "5 mm")],
                  arcs={1: "act_bed_r"})
        self.done(sk)
        self.extrude(act, sk.profiles.item(0), CUT, dist="action_front - action_rear", name="receiver_bed")

        def through(name, x0, x1, y0, y1, width, dist=None, comps=None, corners=False, off=None, start=None):
            corner_r = corners if isinstance(corners, str) else "pocket_r"
            sk = self.sketch(name)
            self.rect(sk, x0, x1, y0, y1)
            self.done(sk)
            for occ in comps or both:
                if start:
                    f = self.extrude(occ, sk.profiles.item(0), CUT, start=start, dist=dist, name=name)
                elif dist:
                    f = self.extrude(occ, sk.profiles.item(0), CUT, dist=dist, name=name)
                elif off:       # off-centre: the cut spans off - width/2 .. off + width/2 across the stock
                    f = self.extrude(occ, sk.profiles.item(0), CUT, start=f"{off} - ({width}) / 2", dist=width, name=name)
                else:
                    f = self.extrude(occ, sk.profiles.item(0), CUT, sym=width, name=name)
                if corners:
                    self.fillet_y_edges(occ, f, corner_r, f"{name}_corners_{occ.component.name}")

        # 1827 F layout, muzzle to butt: receiver front step (action_front), front mounting bolt, locating pin,
        # magazine well, steel cross key, rear mounting bolt, deeper trigger pocket
        through("mag_well", "mag_well_x0 - fit_slide", "mag_well_x1 + fit_slide", f"{fd} - 1 mm", "0 mm",
                "mag_well_width + 2 * fit_slide", corners=True)
        through("trigger_pocket", "act_trig_x0", "act_trig_x1", "-act_trig_depth", "0 mm", "act_trig_w",
                corners="pocket_r + (act_trig_w - trigger_slot_width) / 2", off="bolt_dir * act_trig_off")     # concentric with the opening's corners
        through("trigger_nose", "act_trig_nose_x0", "act_trig_x0 + pocket_r", "-(act_bed_r + act_trig_nose_drop)", "0 mm",
                "act_trig_nose_w", corners=True)        # narrow rear nose of the trigger pocket (scan r47)
        through("trigger_slot", "trigger_slot_x0", "trigger_slot_x1", "finger_hole_y1 - 1 mm", "-act_trig_depth + 1 mm", "trigger_slot_width",
                comps=(main, blk), corners=True)
        # cradle fit 2026-11-29: like the factory stock, the bolt side stays open from the notch all the way back past
        # the action's rear, so the bolt's rear end and the thumb pass when closing the bolt
        through("bolt_notch", "action_rear - 1 mm", "bolt_notch_x + bolt_notch_length / 2",
                "-bolt_notch_depth", "sight_line_above_bore + 60 mm", None, dist="bolt_dir * body_width")
        if self.ev("act_bolt_step_len") > 0.01:     # deeper step at the rear of the notch, for the handle's lever
            through("bolt_step", "bolt_notch_x - bolt_notch_length / 2", "bolt_notch_x - bolt_notch_length / 2 + act_bolt_step_len",
                    "-act_bolt_step_depth", "sight_line_above_bore + 60 mm", None, dist="bolt_dir * body_width")
        # safety-lever notch (#35): a pocket in the cradle's inner side wall at the safety lever, from the wall top down
        # past the bed line, so the lever and the hook that links it under the action clear. The action opening is unchanged.
        through("safety_notch", "safety_x - safety_len / 2", "safety_x + safety_len / 2", "-safety_drop",
                "sight_line_above_bore + 60 mm", None, comps=(act,), start="safety_side * (act_bed_r - 1 mm)",
                dist="safety_side * (safety_d + 1 mm)", corners="2 mm")
        # r51 (Darren 2026-11-30): round the sharp vertical corners where the bolt notch's front end meets the walls.
        # One edge at a time, largest radius that fits (the outer skin beside the safety notch is thin).
        xn = self.ev("bolt_notch_x + bolt_notch_length / 2")
        bd = 1 if self.ev("bolt_dir * 1 mm") > 0 else -1

        def notch_front_edges(occ):
            out = []
            for e in occ.component.bRepBodies.item(0).edges:
                g = e.geometry
                if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not self.sharp(e):
                    continue
                a, c = g.startPoint, g.endPoint
                if (abs(a.x - xn) < 1e-3 and abs(c.x - xn) < 1e-3 and abs(a.z - c.z) < 1e-4 and abs(a.y - c.y) > 0.05
                        and a.z * bd > 0.01):
                    out.append(e)
            return out
        for occ in (act,):      # cradle only: rounding the main body's 4 mm wall end there removed the whole wall
            done = set()
            for _ in range(8):
                todo = [e for e in notch_front_edges(occ) if round(e.geometry.startPoint.z, 3) not in done]
                if not todo:
                    break
                key = round(todo[0].geometry.startPoint.z, 3)
                for r_ in ("3 mm", "1.5 mm", "0.6 mm"):
                    k_ = len(self.problems)
                    e_ = [e for e in notch_front_edges(occ) if round(e.geometry.startPoint.z, 3) == key][:1]
                    if e_ and self.fillet(occ.component, [(e_, r_)], f"notch_front_round_{occ.component.name}") is not None:
                        if r_ != "3 mm":
                            self.notes.append(f"notch_front_round {occ.component.name} z={key}: {r_}")
                        break
                    del self.problems[k_:]
                else:
                    self.notes.append(f"notch_front_round {occ.component.name} z={key}: left sharp")
                done.add(key)
        # recoil abutment (#8, #21): the steel cross key (20.0 across x 5.41 along the bore, rounded ends) stands 4 mm
        # proud of the curved bed; its seat is a round-ended slot under the bed
        sk, fx, down = xz_sketch("cross_key_seat", "-act_bed_r - act_key_d")
        kx0, kx1, kz = "act_key_x - fit_slide", "act_key_x + act_key_w + fit_slide", "act_key_len / 2 + fit_slide"
        self.rect(sk, fx(kx0), fx(kx1), sk._fz(f"-({kz})"), sk._fz(kz))
        self.done(sk)
        f_key = self.extrude(act, sk.profiles.item(0), CUT, dist=up(down, "act_key_d + 6 mm"), name="cross_key_seat")
        self.fillet_y_edges(act, f_key, "(act_key_w + 2 * fit_slide) / 2 - 0.05 mm", "cross_key_ends")

        # mounting bolts (#7, #12, #26): DIN 7984 M6 x 25. The head seat sits act_cbore up from the underside, so the
        # 25 mm bolt reaches act_thread_engage into the action. The rear bolt runs in an aluminium bedding pillar from
        # the bed down to the head seat (head on the pillar, metal to metal). Both holes get one (Darren 2026-11-30):
        # the front pillar breaks about 0.5 mm into the magazine well's front wall, as on his factory stock.
        def drill(name, y_expr, x_expr, d_expr, depth, comps, z_expr="0 mm"):
            sk, fx, down = xz_sketch(name, y_expr)
            self.circle(sk, fx(x_expr), sk._fz(z_expr), d_expr)
            self.done(sk)
            for occ in comps:
                self.extrude(occ, sk.profiles.item(0), CUT, dist=depth if down > 0 else f"-({depth})", name=name)

        drill("front_pillar_bore", "0 mm", "act_screw_front_x", "act_pillar_bore_d", "ibu_depth_max", both)
        drill("rear_pillar_bore", "0 mm", "act_screw_rear_x", "act_pillar_bore_d", "ibu_depth_max", both)
        # Darren 2026-11-30: the rear pillar runs up through the cradle to the bed again (r50's shank-only hole reverted)
        for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
            drill(f"{nm}_screw_counterbore", f"{fd} + act_cbore", x, "act_cbore_d", "act_cbore + 2 mm", (main,))
        # flared magazine entry: a 45 degree funnel round the bottom of the well
        yb, x0, x1 = self.ev(fd), self.ev("mag_well_x0 - fit_slide") - 0.01, self.ev("mag_well_x1 + fit_slide") + 0.01
        zw = self.ev("mag_well_width / 2 + fit_slide") + 0.01
        rim = adsk.core.ObjectCollection.create()
        for e in body("main").edges:
            bb = e.boundingBox
            if (abs(bb.minPoint.y - yb) < 1e-3 and abs(bb.maxPoint.y - yb) < 1e-3 and bb.minPoint.x > x0 and bb.maxPoint.x < x1
                    and bb.minPoint.z > -zw and bb.maxPoint.z < zw):
                rim.add(e)
        if rim.count:
            cf = main.component.features.chamferFeatures
            inp = cf.createInput2()
            inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(rim, self.vi("mag_flare"), True)
            try:
                cf.add(inp).name = "mag_well_flare"
            except Exception as e:
                self.problems.append(f"mag_well_flare: {str(e).splitlines()[0][:120]}")
        else:
            self.problems.append("mag_well_flare: rim not found")
        # #23: round the cusps where the front bolt counterbore breaks into the magazine well and its flare. The head
        # seat (the counterbore's top) keeps its square edge.
        cx0 = self.ev("act_screw_front_x - act_cbore_d / 2") - 0.05
        cx1 = self.ev("mag_well_x1 + fit_slide + mag_flare") + 0.05
        cz = self.ev("act_cbore_d / 2") + 0.05
        cy0, cy1 = self.ev(fd) - 0.05, self.ev(f"{fd} + act_cbore") - 0.03
        cusp = [e for e in body("main").edges
                if self.sharp(e) and e.boundingBox.minPoint.x > cx0 and e.boundingBox.maxPoint.x < cx1
                and abs(e.boundingBox.minPoint.z) < cz and abs(e.boundingBox.maxPoint.z) < cz
                and e.boundingBox.minPoint.y > cy0 and e.boundingBox.maxPoint.y < cy1
                and not e.geometry.objectType.endswith("Circle3D")]
        for r_ in ("cusp_r", "cusp_r / 2", "cusp_r / 4"):
            k_ = len(self.problems)
            if self.fillet(main.component, [(cusp, r_)], "front_cbore_cusps") is not None:
                if r_ != "cusp_r":
                    self.notes.append(f"front_cbore_cusps took {r_} only")
                break
            del self.problems[k_:]
            cusp = [e for e in body("main").edges
                    if self.sharp(e) and e.boundingBox.minPoint.x > cx0 and e.boundingBox.maxPoint.x < cx1
                    and abs(e.boundingBox.minPoint.z) < cz and abs(e.boundingBox.maxPoint.z) < cz
                    and e.boundingBox.minPoint.y > cy0 and e.boundingBox.maxPoint.y < cy1
                    and not e.geometry.objectType.endswith("Circle3D")]
        else:
            self.notes.append(f"front_cbore_cusps: not rounded ({len(cusp)} edges)")
        if self.ev("act_rel_len") > 0.01:
            sk = self.sketch("release_scoop")
            self.poly(sk, [("mag_well_x0 - fit_slide", fd), ("mag_well_x0 - fit_slide - act_rel_len", fd)], arcs={0: "rel_scoop_r"})
            self.done(sk)
            self.extrude(main, sk.profiles.item(0), CUT, sym="mag_well_width + 2 * fit_slide + 2 * mag_flare", name="release_scoop")
        # the block runs under the rear mounting bolt: a hole through the sweep and block for the bolt and key
        drill("rear_bolt_access", fd, "act_screw_rear_x", "act_head_d + 2 mm", "block_height", (blk,))
        drill("locating_pin", "-act_bed_r + 1 mm", "act_pin_x", "act_pin_d", "7 mm", (act,))


        # sling slot (Darren 2026-12-07, r59): the end tab slides in from the rear into a slot inside the hand stop, as
        # wide as the tab, with a semicircular front end for its round tip. A centre channel, as wide and as tall as
        # the brass grommet, runs from the mouth to the bolt line so the raised grommet slides in. One DIN 7984 M5 bolt
        # goes up from a recess in the underside, through the eyelet, into a captive hex nut in a side slot.
        def pocket(name, y_expr, x_end, r, h):
            sk, fx, down = xz_sketch(name, y_expr)
            xr, xc = f"{hp} - 1 mm", f"{x_end} - {r}"
            ring = [(fx(xr), f"-{r}"), (fx(xc), f"-{r}"), (fx(xc), r), (fx(xr), r)]
            if fx("1") != "1":
                ring = [(x, z[1:] if z.startswith("-") else f"-{z}") for x, z in ring]   # keep the arc bulging forward
            self.poly(sk, ring, arcs={1: r})
            self.done(sk)
            self.extrude(hs, sk.profiles.item(0), CUT, dist=up(down, h), name=name)

        pocket("sling_slot", "sling_slot_y", "sling_tip_x", "sling_slot_r", "sling_slot_h")
        pocket("sling_grommet_channel", "sling_chan_y", "sling_hole_x + sling_chan_w / 2", "sling_chan_w / 2", "sling_chan_h")
        sk = self.sketch("sling_nut_slot")
        self.rect(sk, "sling_hole_x - m5_nut_af / 2 - fit_snug", "sling_hole_x + m5_nut_af / 2 + fit_snug",
                  "sling_nut_y", "sling_nut_y + m5_nut_m + 2 * fit_snug")
        self.done(sk)
        self.extrude(hs, sk.profiles.item(0), CUT, start="face_side * (m5_nut_af / 2 + 1 mm)", dist="-face_side * body_width",
                     name="sling_nut_slot")
        drill("sling_bolt_hole", "sling_nut_y + m5_nut_m + 4 mm", "sling_hole_x", "cap_screw_d",
              "sling_nut_y + m5_nut_m + 4 mm - hs_bot_y + 1 mm", (hs,))
        drill("sling_bolt_counterbore", "hs_bot_y + sling_cbore", "sling_hole_x", "cap_head_d + 1 mm", "sling_cbore + 1 mm", (hs,))

        sk = self.yz_sketch("barrel_channel", "action_front")   # half-round, like the receiver bed
        self.poly(sk, [("-barrel_r", "5 mm"), ("-barrel_r", "0 mm"), ("barrel_r", "0 mm"), ("barrel_r", "5 mm")],
                  arcs={1: "barrel_r"})
        self.done(sk)
        for occ in (main, fore):
            self.extrude(occ, sk.profiles.item(0), CUT, dist="forend_tip + tip_round - action_front", name="barrel_channel")

        # ---- joints (#24, Darren 2026-11-28): a printed, tapered sliding dovetail at each joint carries the load. The
        # tail (on the rear stock / forestock) has 60 degree flanks, is wide at its base and narrows 1:20 along its
        # length, so it wedges tight as one hidden axial ISO 4762 M6 bolt pulls it home into a captive ISO 4032 nut
        # in the main body. A DIN 2093 disc spring under the head keeps the preload as PAHT-CF creeps. A 2 mm EPDM
        # cord in a groove round the tail seals the joint face. One fixed joint size: the stock length changes by
        # reprinting the rear stock.
        def trap(sk, y, h, w, d):
            """Dovetail section in a YZ sketch: base w at the bottom, flanks at dt_angle, every edge offset by d."""
            bot = f"({w}) / 2 + ({d}) * (1 + cos(dt_angle)) / sin(dt_angle)"
            top = f"({w}) / 2 - ({h}) / tan(dt_angle) + ({d}) * (1 - cos(dt_angle)) / sin(dt_angle)"
            yb_, yt_ = f"{y} - ({h}) / 2 - ({d})", f"{y} + ({h}) / 2 + ({d})"
            return self.poly(sk, [(f"-({bot})", yb_), (bot, yb_), (top, yt_), (f"-({top})", yt_)])

        tp = "tan(dt_taper)"

        def dovetail(label, carrier, x_lo, length, grow, y, h, w):
            """Tail on `carrier` from x_lo along +X; grow = True when it gets wider toward +X (front joint)."""
            sk = self.yz_sketch(f"{label}_tail", x_lo)
            d0 = f"-({length}) * {tp}" if grow else "0 mm"
            trap(sk, y, h, w, d0)
            self.done(sk)
            for occ in (carrier if isinstance(carrier, tuple) else (carrier,)):
                self.extrude(occ, sk.profiles.item(0), JOIN, dist=length, taper="dt_taper" if grow else "-dt_taper",
                             name=f"{label}_tail")

        def socket(label, x_lo, length, grow, y, h, w):
            sk = self.yz_sketch(f"{label}_socket", x_lo)
            d0 = f"fit_snug - ({length}) * {tp}" if grow else "fit_snug"
            trap(sk, y, h, w, d0)
            self.done(sk)
            self.extrude(main, sk.profiles.item(0), CUT, dist=length, taper="dt_taper" if grow else "-dt_taper",
                         name=f"{label}_socket")

        def seal(label, x_face, inward, y, h, w):
            sk = self.yz_sketch(f"{label}_seal", f"{x_face} - 0.5 mm" if inward > 0 else f"{x_face} - seal_depth")
            trap(sk, y, h, w, "seal_off + seal_w")
            trap(sk, y, h, w, "seal_off")
            self.done(sk)
            ring = [pr for pr in self.profiles(sk) if pr.profileLoops.count == 2]
            self.extrude(main, ring, CUT, dist="seal_depth + 0.5 mm", name=f"{label}_seal_groove")

        def nut_slot(label, x0, y, top, comps):
            """Hex pocket matched to the nut (flats vertical, so it cannot turn), opening up to `top`."""
            sk = self.yz_sketch(f"{label}_nut_slot", x0)
            h, c2 = "nut_slot_af / 2", "nut_slot_af / 2 / (2 * cos(30 deg))"
            self.poly(sk, [("0 mm", f"{y} - 2 * {c2}"), (h, f"{y} - {c2}"), (h, top), (f"-{h}", top), (f"-{h}", f"{y} - {c2}")])
            self.done(sk)
            for occ in comps:
                self.extrude(occ, sk.profiles.item(0), CUT, dist="nut_slot_len", name=f"{label}_nut_slot")

        def x_hole(label, x0, length, y, d, comps):
            sk = self.yz_sketch(f"{label}", x0)
            self.circle(sk, "0 mm", y, d)
            self.done(sk)
            for occ in comps:
                self.extrude(occ, sk.profiles.item(0), CUT, dist=length, name=label)

        # rear joint: the rear stock's tail into the main body; it is locked by the bolt up through the grip (r53, cut
        # after the grip is built)
        ry, rh, rw, rl = "rear_tongue_y", "rear_tongue_height", "rear_tongue_width", "rear_tongue_length"
        dovetail("rear", tuple(o for o, _ in rears), "rear_split - 1 mm", f"{rl} + 1 mm", False, ry, rh, rw)
        socket("rear", "rear_split - 1 mm", f"{rl} + 1 mm + dt_tip_gap", False, ry, rh, rw)
        seal("rear", "rear_split", 1, ry, rh, rw)
        # front joint: the forestock's tail into the main body; the head sits in a pocket under the forestock (closed by
        # a snap-in cover) and the nut drops into a slot that opens up into the barrel channel
        fy, fh, fw, fl = "front_tongue_y", "front_tongue_height", "front_tongue_width", "front_tongue_length"
        dovetail("front", fore, f"front_split - {fl}", f"{fl} + 1 mm", True, fy, fh, fw)
        socket("front", f"front_split - {fl} - dt_tip_gap", f"{fl} + 1 mm + dt_tip_gap", True, fy, fh, fw)
        seal("front", "front_split", -1, fy, fh, fw)
        # r53: the front joint bolt goes straight up from the underside (cut below, with the rear one)

        skin_m = "cast_z + mag_side * butt_w / 2"
        skin_pl = self.offset_plane("bungee_clamp_plane", skin_m)

        def zcut(occ, sk, d0, d1, name, op=None, bodies=None):
            """Extrude a skin-plane sketch from depth d0 to d1 below the back (mag-side) face."""
            return self.extrude(occ, self.profiles(sk), op or CUT, start=f"(-mag_side) * ({d0})",
                                dist=f"(-mag_side) * (({d1}) - ({d0}))", name=name, bodies=bodies)

        def stadium(sk, cx, cy, w, l):
            """Rounded bar outline on the skin plane: w along X, l along Y, round ends."""
            self.rect(sk, f"{cx} - ({w}) / 2", f"{cx} + ({w}) / 2", f"{cy} - ({l}) / 2 + ({w}) / 2", f"{cy} + ({l}) / 2 - ({w}) / 2")
            for sg in ("+", "-"):
                self.circle(sk, cx, f"{cy} {sg} (({l}) / 2 - ({w}) / 2)", w)

        def hexagon(sk, cx, cy, af):
            h, c2 = f"({af}) / 2", f"({af}) / 2 / (2 * cos(30 deg))"
            pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
            self.poly(sk, [(f"{cx} + ({u})", f"{cy} + ({v})") for u, v in pts])

        def rear_round_window(occ, corners_, x_lo, x_hi, y_lo, y_hi, label):
            """Round each window corner (a corner that will not take its round gets a smaller one), then round the
            window rims with strut_round so the struts are rounded bars."""
            for i, (pt, r) in enumerate(corners_):
                for rr_ in (r, f"({r}) / 2", f"({r}) / 4"):
                    k = len(self.problems)
                    cx, cy = self.ev(pt[0]), self.ev(pt[1])
                    edges = [e for e in occ.component.bRepBodies.item(0).edges
                             if self.z_edge(e) and abs(self.z_edge(e)[0] - cx) < 0.03 and abs(self.z_edge(e)[1] - cy) < 0.03]
                    if self.fillet(occ.component, [(edges, rr_)], f"{label}_corner_{i}") is not None:
                        break
                    if rr_ != f"({r}) / 4":
                        del self.problems[k:]

            def not_window(e):
                m = self.mid(e)
                return not (x_lo < m.x < x_hi and y_lo < m.y < y_hi)

            self.round_faces(occ, "butt_w / 2", "strut_round", "strut_round", zc="cast_z", skip=not_window,
                             half_max="plate_w / 2", chain=True)

        for occ, kind in rears:
            # harness bungees (#14, #17, #37): two 8 mm cords, 28 c-c one above the other, pass straight through
            # rounded holes from the harness side and are clamped on the back face (r62, below). r58: each butt has its
            # own cord position (bungee_x_skel ahead of the skeleton's front window, bungee_x_fork in the fork's core).
            # r62: the pass-through clamp only fits the swept fork; the hidden skeleton has no cord holes (bungee_x_skel)
            if kind == 2:
                bx, pit = ("bungee_x_fork", "bungee_pitch / 2") if kind == 2 else ("bungee_x_skel", "bungee_pitch / 2")
                by_ = "bungee_y_fork" if kind == 2 else "bungee_y_skel"
                tag = "" if occ is rear else "_alt"
                sk = self.sketch(f"bungee_holes{tag}")
                for sg in ("+", "-"):
                    self.circle(sk, bx, f"{by_} {sg} {pit}", "bungee_hole_d")
                self.done(sk)
                self.extrude(occ, self.profiles(sk), CUT, start=f"cast_z - mag_side * (butt_w / 2 + 1 mm)",
                             dist="mag_side * (butt_w / 2 + 3 mm)", name="bungee_holes")
                hx_, hr_ = self.ev(bx), self.ev("bungee_hole_d") / 2
                hys = (self.ev(f"{by_} + {pit}"), self.ev(f"{by_} - {pit}"))
                zface = self.ev("cast_z - mag_side * butt_w / 2")
                rims = [e for e in occ.component.bRepBodies.item(0).edges if e.geometry.objectType.endswith("Circle3D")
                        and abs(e.geometry.radius - hr_) < 0.01 and abs(e.geometry.center.x - hx_) < 0.01
                        and any(abs(e.geometry.center.y - h_) < 0.01 for h_ in hys) and abs(e.geometry.center.z - zface) < 0.01]
                for r_ in ("bungee_round", "bungee_round / 2"):
                    k_ = len(self.problems)
                    if self.fillet(occ.component, [(rims, r_)], "bungee_hole_rims") is not None:
                        break
                    if r_ != "bungee_round / 2":
                        del self.problems[k_:]
                # r62 (Darren 2026-12-07, factory stock photo): on the back face each cord runs from its hole toward the
                # butt in an open groove, converging side by side under the clamp bar, then on past it to a round end where
                # the tail leaves. The bar sits flush in a pocket; two DIN 7984 M5 x 20 bolts pull it onto the cords into
                # captive ISO 4032 nuts in hex pockets on the harness face. Heads in counterbores, nothing proud.
                xc = f"{bx} - bcp_conv"
                xbar = f"{xc} - bcp_bar_w / 2 - 1 mm"
                xe = f"{xc} - bcp_bar_w - 1 mm - bcp_tail"
                hw_ = "bungee_hole_d / 2"
                sk = self.sketch(f"bungee_grooves{tag}", skin_pl)
                for sg in ("+", "-"):
                    yh, yc = f"{by_} {sg} {pit}", f"{by_} {sg} bcp_cord_dy"
                    self.poly(sk, [(bx, f"{yh} - {hw_}"), (bx, f"{yh} + {hw_}"), (xc, f"{yc} + {hw_}"), (xc, f"{yc} - {hw_}")])
                    self.rect(sk, xe, xc, f"{yc} - {hw_}", f"{yc} + {hw_}")
                    self.circle(sk, xc, yc, "bungee_hole_d")
                    self.circle(sk, xe, yc, "bungee_hole_d")
                self.done(sk)
                zcut(occ, sk, "-1 mm", "bcp_groove_d", "bungee_grooves")
                sk = self.sketch(f"bungee_bar_pocket{tag}", skin_pl)
                stadium(sk, xbar, by_, "bcp_bar_w + 2 * fit_slide", "bcp_bar_l + 2 * fit_slide")
                self.done(sk)
                zcut(occ, sk, "-1 mm", "bcp_bar_t", "bungee_bar_pocket")
                sk = self.sketch(f"bungee_bolt_holes{tag}", skin_pl)
                for sg in ("+", "-"):
                    self.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_screw_d")
                self.done(sk)
                zcut(occ, sk, "bcp_bar_t - 0.5 mm", "bcp_nut_z + 0.5 mm", "bungee_bolt_holes")
                sk = self.sketch(f"bungee_nut_pockets{tag}", skin_pl)
                for sg in ("+", "-"):
                    hexagon(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "m5_nut_af + 2 * fit_snug")
                self.done(sk)
                zcut(occ, sk, "bcp_nut_z - fit_snug", "butt_w + 1 mm", "bungee_nut_pockets")
                if occ is rear:
                    cl = occs["ccover"]
                    sk = self.sketch("bungee_clamp_bar", skin_pl)
                    stadium(sk, xbar, by_, "bcp_bar_w", "bcp_bar_l")
                    self.done(sk)
                    zcut(cl, sk, "0 mm", "bcp_bar_t", "bungee_clamp_bar", op=NEW)
                    cbody = [cl.component.bRepBodies.item(0)]
                    sk = self.sketch("bungee_clamp_holes", skin_pl)
                    for sg in ("+", "-"):
                        self.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_screw_d")
                    self.done(sk)
                    zcut(cl, sk, "-1 mm", "bcp_bar_t + 1 mm", "bungee_clamp_holes", bodies=cbody)
                    sk = self.sketch("bungee_clamp_cbores", skin_pl)
                    for sg in ("+", "-"):
                        self.circle(sk, xbar, f"{by_} {sg} bcp_bolt_dy", "cap_head_d + 0.5 mm")
                    self.done(sk)
                    zcut(cl, sk, "-1 mm", "bcp_cbore", "bungee_clamp_cbores", bodies=cbody)

            if kind == 1:
                # ---- skeleton butt: one thickness (butt_w) opened by two windows. The rear window follows the butt
                # plate's curve, so the plate post is one even band; every window corner is a large round and every
                # strut edge is rounded.
                top, low = "rs_win_top", "rs_win_low_y"
                r2a, r2b = "rs_rib2_x - frame_rib / 2", "rs_rib2_x + frame_rib / 2"
                sk = self.sketch(f"butt_windows{tag}")
                w1 = [("rs_post_top_x", top), (r2a, top), rib_hit(r2a), ("rs_win_low_x", low), ("rs_post_low_x", low)]
                w2 = [(r2b, top), ("rs_win_front_x", top), rib_hit(r2b)]
                self.poly(sk, w1, arcs={4: "buttplate_curve_radius"})
                self.poly(sk, w2)
                self.done(sk)
                self.extrude(occ, self.profiles(sk), CUT, sym="2 * body_width", name="butt_windows")
                full, half_r = "win_round", "win_round / 2"
                rear_round_window(occ, ((w1[0], full), (w1[1], full), (w1[2], full), (w1[3], half_r), (w1[4], full),
                                        (w2[0], "win_round * 2 / 3"), (w2[1], "win_round * 2 / 3"), (w2[2], half_r)),
                                  self.ev("rs_post_low_x") - 3, self.ev("rs_win_front_x") + 0.05,
                                  self.ev(low) - 0.005, self.ev(top) + 0.005, "butt_window")
            else:
                # ---- swept fork (r58): one rounded teardrop window. Tip forward at the fork node, top edge under the
                # comb, rear edge plate_thickness ahead of the curved plate face, lower edge concentric with the arm.
                T, C1, C2 = ("fork_tip_x", "fork_tip_y"), ("fork_post_top_x", "fork_win_top"), ("fork_win_low_x", "fork_win_low_y")
                plate_c = (self.ev("-lop_heel - sqrt(buttplate_curve_radius ^ 2 - buttplate_length ^ 2 / 4) + plate_thickness"),
                           self.ev("-buttplate_drop"))
                sk = self.sketch(f"fork_window{tag}")
                self.poly(sk, [T, C1, C2], arcs={1: ("buttplate_curve_radius", self.away(C1, C2, plate_c)),
                                                 2: ("fork_win_r", self.away(C2, T, fork_c))})
                self.done(sk)
                self.extrude(occ, self.profiles(sk), CUT, sym="2 * body_width", name="fork_window")
                rear_round_window(occ, ((T, "fork_tip_r"), (C1, "win_round"), (C2, "win_round * 2 / 3")),
                                  self.ev("fork_win_low_x") - 3, self.ev("fork_tip_x") + 0.05,
                                  self.ev("fork_win_low_y") - 0.005, self.ev("fork_win_top") + 0.005, "fork_window")
                self.spare_rounds(occ, CUT)

        # prone-strap bungee tie-off: a small rounded hole side to side through the toe of the butt (both butts)
        sk = self.sketch("strap_hole")
        self.circle(sk, "strap_hole_x", "strap_hole_y", "strap_hole_d")
        self.done(sk)
        hx, hy, hr = self.ev("strap_hole_x"), self.ev("strap_hole_y"), self.ev("strap_hole_d") / 2
        for occ, _ in rears:
            self.extrude(occ, self.profiles(sk), CUT, sym="2 * body_width", name="strap_hole")
            rims = [e for e in occ.component.bRepBodies.item(0).edges if e.geometry.objectType.endswith("Circle3D")
                    and abs(e.geometry.radius - hr) < 0.01 and abs(e.geometry.center.x - hx) < 0.01 and abs(e.geometry.center.y - hy) < 0.01]
            self.fillet(occ.component, [(rims, "strap_hole_round")], "strap_hole_round")

        # ---- forestock: spare-mag slots on the away side (#18, #19). Each slot is straight, 36 x 9.5 with 4 mm corners,
        # its axis leaning mag_slot_tilt toward the butt going in, so the mag's base plate (7-8 degrees off square to
        # the body) sits flush. A tab cut free on three sides in the slot's lower long wall carries a hemispherical nub
        # that clicks into the mag's indent.
        s, ct_, st_ = "mag_side", "cos(mag_slot_tilt)", "sin(mag_slot_tilt)"

        def slot_pt(xc, w, t):
            """Model (x, z) of a point w along the slot (toward the muzzle) and t deep along its axis from the mouth centre."""
            return (f"{xc} + ({w}) * {ct_} - ({t}) * {st_}",
                    f"{s} * mag_mouth_z - {s} * (({w}) * {st_} + ({t}) * {ct_})")

        def slot_quad(name, y_expr, xc, w0, w1_, t0, t1):
            sk, fx, down = xz_sketch(name, y_expr)
            pts = [slot_pt(xc, w0, t0), slot_pt(xc, w1_, t0), slot_pt(xc, w1_, t1), slot_pt(xc, w0, t1)]
            self.poly(sk, [(fx(x_), sk._fz(z_)) for x_, z_ in pts])
            self.done(sk)
            return sk, down

        yb_s = "mag_holder_top - mag_slot_h"
        # raised pad (Darren 2026-12-07, r59): one rounded pad, mag_pad_h proud, round the whole row; the slot mouths
        # are on its face, so the slots reach mag_pad_h less deep into the forestock and the mags sit the same.
        px0, px1 = "mag_holder_start - mag_pad_end", \
            "mag_holder_start + mag_holder_count * mag_slot_len + (mag_holder_count - 1) * mag_holder_wall + mag_pad_end"
        py0, py1 = f"{yb_s} - mag_pad_margin", "mag_holder_top + mag_pad_margin"
        sk = self.sketch("mag_pad")
        self.rect(sk, px0, px1, py0, py1)
        self.done(sk)
        f_pad = self.extrude(fore, sk.profiles.item(0), JOIN, start="mag_side * (body_width / 2 - 1 mm)",
                             dist="mag_side * (mag_pad_h + 1 mm)", name="mag_pad", bodies=[body("fore")])
        self.fillet_z_edges(fore, f_pad, "mag_pad_r", "mag_pad_corners")
        side_sign = self.ev("mag_side * 1 mm")
        bx0, bx1, by0, by1 = self.ev(px0) - 0.1, self.ev(px1) + 0.1, self.ev(py0) - 0.1, self.ev(py1) + 0.1

        def off_pad(e):
            m = self.mid(e)
            return not (m.z * side_sign > 0 and bx0 < m.x < bx1 and by0 < m.y < by1)

        self.round_faces(fore, "mag_mouth_z", "mag_pad_round", "mag_pad_round", skip=off_pad)
        self.round_faces(fore, "body_width / 2", "mag_pad_fillet", "mag_pad_blend", skip=off_pad)
        tilt = self.um.evaluateExpression("mag_slot_tilt", "deg")          # radians
        ax = (-math.sin(tilt), -self.ev("mag_side * 1 mm") * 10 * math.cos(tilt))
        for i in range(round(self.d.userParameters.itemByName("mag_holder_count").value)):
            xc = f"(mag_holder_start + mag_slot_len / 2 + {i} * (mag_slot_len + mag_holder_wall))"
            sk, down = slot_quad(f"mag_slot_{i}", yb_s, xc, "-mag_slot_len / 2", "mag_slot_len / 2", "-6 mm", "mag_slot_depth")
            f_sl = self.extrude(fore, sk.profiles.item(0), CUT, dist=up(down, "mag_slot_h"), name=f"mag_slot_{i}")
            long_e = {}
            for fc in f_sl.faces:
                for e in fc.edges:
                    g = e.geometry
                    if g.curveType != adsk.core.Curve3DTypes.Line3DCurveType or not self.sharp(e):
                        continue
                    a_, b_ = g.startPoint, g.endPoint
                    dx_, dz_ = b_.x - a_.x, b_.z - a_.z
                    n_ = math.hypot(dx_, dz_)
                    if abs(a_.y - b_.y) < 1e-4 and n_ > 1 and abs(dx_ * ax[1] - dz_ * ax[0]) / n_ < 0.01:
                        long_e[e.tempId] = e
            self.fillet(fore.component, [(list(long_e.values()), "mag_slot_r")], f"mag_slot_{i}_corners")
            # retention tab (#19): relief under it and slits round three sides, then the tab itself, joined at its root
            sk, down = slot_quad(f"mag_tab_relief_{i}", yb_s, xc, "-(mtab_w / 2 + mtab_slit)", "mtab_w / 2 + mtab_slit",
                                 "mtab_d0 - mtab_slit", "mtab_d0 + mtab_len")
            self.extrude(fore, sk.profiles.item(0), CUT, dist=up(down, "-(mtab_t + mtab_gap)"), name=f"mag_tab_relief_{i}")
            sk, down = slot_quad(f"mag_tab_{i}", yb_s, xc, "-mtab_w / 2", "mtab_w / 2", "mtab_d0", "mtab_d0 + mtab_len + 1 mm")
            self.extrude(fore, sk.profiles.item(0), JOIN, dist=up(down, "-mtab_t"), name=f"mag_tab_{i}", bodies=[body("fore")])
            # nub (#10): a sphere of mnub_d, its centre just under the wall so it stands mnub_proud
            nx, nz = slot_pt(xc, "0 mm", "mnub_depth")
            ny = f"{yb_s} - (mnub_d / 2 - mnub_proud)"
            pl = self.offset_plane(f"mag_nub_plane_{i}", nz)
            sk = self.sketch(f"mag_nub_{i}", pl)
            self.poly(sk, [(nx, f"{ny} - mnub_d / 2"), (nx, f"{ny} + mnub_d / 2")], arcs={0: "mnub_d / 2"})
            self.done(sk)
            axis_line = sk.sketchCurves.sketchLines.item(sk.sketchCurves.sketchLines.count - 1)
            rv = fore.component.features.revolveFeatures
            rin = rv.createInput(sk.profiles.item(0), axis_line, JOIN)
            rin.setAngleExtent(False, self.vi("360 deg"))
            rin.creationOccurrence = fore
            rin.participantBodies = [body("fore").createForAssemblyContext(fore)]
            try:
                rv.add(rin).name = f"mag_nub_{i}"
            except Exception as e:
                self.problems.append(f"mag_nub_{i}: {str(e).splitlines()[0][:120]}")
        # lead-in: the mouth of every slot is rounded, so a magazine finds its way in and seats easily
        mx0 = self.ev("mag_holder_start - 6 mm")
        mx1 = self.ev("mag_holder_start + mag_holder_count * (mag_slot_len + mag_holder_wall) + 6 mm")
        my0, my1 = self.ev("mag_holder_top - mag_slot_h") - 0.005, self.ev("mag_holder_top") + 0.005
        def not_slot_mouth(e):
            m = self.mid(e)
            return not (m.z * side_sign > 0 and mx0 < m.x < mx1 and my0 < m.y < my1)

        self.round_faces(fore, "mag_mouth_z", "mag_lead_r", "mag_slot_lead_in", skip=not_slot_mouth)

        face = self.offset_plane("flute_side_plane", "-mag_side * body_width / 2")     # the side opposite the slots
        # flutes: shallow recesses on both sides of the main body, on the line of the spare-mag slots. They stop
        # short of the IBU marking surface. The forestock's harness side is plain (Darren 2026-11-24: no indents).
        sk = self.sketch("body_flute")
        self.rect(sk, "flute_x0", "flute_x1", "mag_holder_top - mag_slot_h", "mag_holder_top")
        self.done(sk)
        for nm, start in (("p", "body_width / 2 - flute_d"), ("n", "-(body_width / 2) - 1 mm")):
            fl = self.extrude(main, sk.profiles.item(0), CUT, start=start, dist="flute_d + 1 mm", name=f"body_flute_{nm}")
            self.fillet_z_edges(main, fl, "mag_slot_r", f"body_flute_corners_{nm}")

        self.marking(main, CUT)

        # harness module (Darren 2026-11-24, sizes #13): a raised boss on the forestock's side, one piece with it, with
        # the T-slot in it. Mouth toward the butt, stop toward the muzzle: carried muzzle up, the rifle's weight pulls
        # the harness block against the stop, so a loose nut cannot let the rifle slide off. The harness's fixed piece
        # drops into the mouth, slides forward under the two 5 mm lips until its neck meets the rounded end of the
        # slot at harness_front_position, and the nylock nut pulls the movable block down on the lips.
        hx, hy = "harness_front_position", "mini_y"
        x_stop = f"{hx} + mini_block_len / 2 + 0.5 mm"          # front end of the track
        x_lips = f"{hx} - mini_block_len / 2 - 1 mm"            # lips end here; the mouth is behind
        x_end = f"{hx} - mini_block_len / 2 - mini_entry_len"   # rear end of the mouth
        half = "(mini_track_w / 2 + mini_wall)"
        sk = self.sketch("harness_boss", face)
        self.rect(sk, f"{x_end} - mini_wall", f"{x_stop} + mini_wall", f"{hy} - {half}", f"{hy} + {half}")
        self.done(sk)
        boss = self.extrude(fore, sk.profiles.item(0), JOIN, dist="-mag_side * mini_boss_h", name="harness_boss")
        self.fillet_z_edges(fore, boss, "mini_boss_corner", "harness_boss_corners")
        z_top = abs(self.ev("body_width / 2 + mini_boss_h"))
        rim = [e for e in body("fore").edges
               if self.sharp(e) and abs(abs(e.startVertex.geometry.z) - z_top) < 1e-3 and abs(abs(e.endVertex.geometry.z) - z_top) < 1e-3]
        self.fillet(fore.component, [(rim, "mini_boss_round")], "harness_boss_round")
        top_pl = self.offset_plane("harness_boss_top", "-mag_side * (body_width / 2 + mini_boss_h)")
        sk = self.sketch("harness_track", top_pl)               # the track under the lips, and the mouth's floor
        self.rect(sk, x_end, x_stop, f"{hy} - mini_track_w / 2", f"{hy} + mini_track_w / 2")
        self.done(sk)
        self.extrude(fore, sk.profiles.item(0), CUT, start="mag_side * mini_lip_t", dist="mag_side * mini_track_h",
                     name="harness_track")
        sk = self.sketch("harness_neck_slot", top_pl)           # the opening between the lips; its front end is the stop
        self.rect(sk, x_end, f"{hx} + mini_neck_w / 2", f"{hy} - mini_neck_w / 2 - fit_slide", f"{hy} + mini_neck_w / 2 + fit_slide")
        self.done(sk)
        f2 = self.extrude(fore, sk.profiles.item(0), CUT, dist="mag_side * (mini_lip_t + 0.1 mm)", name="harness_neck_slot")
        self.fillet_z_edges(fore, f2, "mini_neck_w / 2 - 0.5 mm", "harness_neck_slot_end")
        sk = self.sketch("harness_mouth", top_pl)               # where the block drops in
        self.rect(sk, x_end, x_lips, f"{hy} - mini_track_w / 2", f"{hy} + mini_track_w / 2")
        self.done(sk)
        self.extrude(fore, sk.profiles.item(0), CUT, dist="mag_side * (mini_lip_t + 0.1 mm)", name="harness_mouth")

        # ---- grip (#30): rigid, the outside shape the TPU sleeve had, sized to the hand (girth PI x M, length J,
        # palm swell G / 20). Part of the lower unit; texture comes from a fuzzy-skin modifier in the slicer.
        gtop, gbot = "grip_top_y", "grip_top_y - grip_length"
        gt3 = f"{gtop} + 3 mm"
        sk = self.sketch("grip")
        self.poly(sk, [(gf(gt3), gt3), (gb(gt3), gt3), (gb(gbot), gbot), (gf(gbot), gbot)], arcs={1: "grip_back_r"})
        self.done(sk)
        self.extrude(blk, sk.profiles.item(0), NEW, start="grip_z0", dist="face_side * grip_width", name="grip")
        g_b = last("block")
        long_edges = {}
        for f in g_b.faces:
            g = f.geometry
            if g.surfaceType == adsk.core.SurfaceTypes.PlaneSurfaceType and abs(g.normal.z) > 0.99:
                for e in f.edges:
                    if abs(e.startVertex.geometry.y - e.endVertex.geometry.y) > 0.1:
                        long_edges[e.tempId] = e
        self.fillet(blk.component, [(list(long_edges.values()), "grip_round")], "grip_girth")
        y_gb = self.ev(gbot)
        g_b = last("block")
        bottom = [e for e in g_b.edges if abs(e.startVertex.geometry.y - y_gb) < 1e-3 and abs(e.endVertex.geometry.y - y_gb) < 1e-3]
        k_ = len(self.problems)
        if self.fillet(blk.component, [(bottom, "4 mm")], "grip_bottom_round") is None:
            del self.problems[k_:]
            self.notes.append("grip_bottom_round: left square")
        # the rail narrows toward the grip, so it runs into the grip's rounded front without shoulders. The wedges
        # are trimmed to the grip's shape first, so they only take rail that stands outside the grip.
        sk, fx, down = xz_sketch("rail_taper", f"{fh0} + guard_rear_r")
        xa, xe = f"({gf(fh0)} + guard_rear_r + rail_taper_len)", f"({gf(gbm)} - 6 mm)"
        for sgn in ("", "-"):
            self.poly(sk, [(fx(xa), f"{sgn}(guard_width / 2 + 1 mm)"), (fx(xe), f"{sgn}(guard_width / 2 + 1 mm)"),
                           (fx(xe), f"{sgn}(rail_taper_w)")])
        self.done(sk)
        depth = "guard_rear_r + guard_bar + 1 mm"
        self.extrude(blk, self.profiles(sk), NEW, dist=depth if down > 0 else f"-({depth})", name="rail_taper")
        bc = blk.component.bRepBodies
        for i in range(2, bc.count):
            self.combine((blk, bc.item(i)), [(blk, bc.item(1))], CUT, "rail_taper_trim")
        wedges = [(blk, bc.item(i)) for i in range(2, bc.count)]
        self.combine((blk, bc.item(0)), wedges, CUT, "rail_taper_cut", keep=False)
        self.combine((blk, bc.item(0)), [(blk, bc.item(1))], JOIN, "grip_join", keep=False)
        # the stock gets a pocket that matches everything the lower unit pushes up into it (plate, guard leg, grip top)
        self.combine((main, body("main")), [(blk, body("block"))], CUT, "lower_pocket")

        # ---- front joint bolt (r53): up from the main body's underside, head on the tail, nut from the barrel channel
        drill("fjv_hole", "fjv_tip_y + 1 mm", "fjv_x", "hole_d_bolt", "fjv_tip_y + 1 mm - fjv_tail_y + 1 mm", (main, fore))
        drill("fjv_recess", "fjv_tail_y + 1.5 mm", "fjv_x", "rj_cbore_d", "fjv_tail_y + forend_depth + 2.5 mm", (main,))
        sk, fx, down = xz_sketch("fjv_nut_pocket", "fjv_nut_y0")
        h, c2 = "nut_slot_af / 2", "nut_slot_af / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(fx(f"fjv_x + ({a})"), sk._fz(f"({b})")) for b, a in pts])
        self.done(sk)
        self.extrude(main, sk.profiles.item(0), CUT, dist=up(down, "-barrel_r - fjv_nut_y0 + 2 mm"), name="fjv_nut_pocket")

        # ---- rear joint bolt (r53): straight up from the grip base through the tail into a nut above it
        gbase = "grip_top_y - grip_length"
        drill("rjg_hole", "rjg_tip_y + 1 mm", "rjg_x", "hole_d_bolt", f"rjg_tip_y + 2 mm - ({gbase})", (main, rear, occs["rear_alt"], blk))
        drill("rjg_pillar_bore", "rjg_pillar_top", "rjg_x", "act_pillar_bore_d", "rjg_pillar_len + 0.5 mm", (main, blk))
        sk, fx, down = xz_sketch("rjg_recess", gbase + " - 1 mm")
        self.circle(sk, fx("rjg_x"), sk._fz("0 mm"), "rj_cbore_d")
        self.done(sk)
        self.extrude(blk, sk.profiles.item(0), CUT, dist=up(down, f"rjg_seat_y - ({gbase}) + 1 mm"), name="rjg_recess")
        # hex nut pocket (flats along X, so it cannot turn) from the nut seat up through the cradle floor: the nut drops in
        # from the action inlet and the receiver sits over it
        sk, fx, down = xz_sketch("rjg_nut_pocket", "rjg_nut_y0")
        h, c2 = "nut_slot_af / 2", "nut_slot_af / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(fx(f"rjg_x + ({a})"), sk._fz(f"({b})")) for b, a in pts])
        self.done(sk)
        for occ in (main, act):
            self.extrude(occ, sk.profiles.item(0), CUT, dist=up(down, "stock_top_y - rjg_nut_y0 + 1 mm"), name="rjg_nut_pocket")

        # ---- bought parts, so the joints read in the model and the no-snag check can test them; not printed
        hw = root.occurrences.addNewComponent(adsk.core.Matrix3D.create())
        hw.component.name = "hardware_bought"
        occs["hw"] = hw

        def hw_x(label, x0, length, y, d, d_in=None, z="0 mm"):
            sk = self.yz_sketch(f"hw_{label}", x0)
            self.circle(sk, f"-({z})", y, d)
            if d_in:
                self.circle(sk, f"-({z})", y, d_in)
            self.done(sk)
            prs = [pr for pr in self.profiles(sk) if pr.profileLoops.count == (2 if d_in else 1)]
            self.extrude(hw, prs[:1], NEW, dist=length, name=f"hw_{label}")

        def hw_y(label, y0, length, x, z, d, d_in=None):
            sk, fx, down = xz_sketch(f"hw_{label}", y0)
            self.circle(sk, fx(x), sk._fz(z), d)
            if d_in:
                self.circle(sk, fx(x), sk._fz(z), d_in)
            self.done(sk)
            prs = [pr for pr in self.profiles(sk) if pr.profileLoops.count == (2 if d_in else 1)]
            self.extrude(hw, prs[:1], NEW, dist=up(down, length), name=f"hw_{label}")

        def hw_nut(label, x0, y):
            sk = self.yz_sketch(f"hw_{label}", x0)
            h, c2 = "nut_af / 2", "nut_af / 2 / (2 * cos(30 deg))"
            self.poly(sk, [("0 mm", f"{y} - 2 * {c2}"), (h, f"{y} - {c2}"), (h, f"{y} + {c2}"),
                           ("0 mm", f"{y} + 2 * {c2}"), (f"-{h}", f"{y} + {c2}"), (f"-{h}", f"{y} - {c2}")])
            self.done(sk)
            self.extrude(hw, sk.profiles.item(0), NEW, dist="nut_m", name=f"hw_{label}")

        # rear joint (r53): up through the grip; washer on the recess seat, disc spring, head below, nut above the tail
        hw_y("rear_joint_pillar", "rjg_seat_y", "rjg_pillar_len", "rjg_x", "0 mm", "act_pillar_d", "act_pillar_id")
        hw_y("rear_washer", "rjg_seat_y - washer_t", "washer_t", "rjg_x", "0 mm", "washer_d", "6.4 mm")
        hw_y("rear_disc", "rjg_head_y", "disc_h", "rjg_x", "0 mm", "disc_d", "6.2 mm")
        hw_y("rear_head", "rjg_head_y - bolt_head_h", "bolt_head_h", "rjg_x", "0 mm", "bolt_head_d")
        hw_y("rear_shank", "rjg_head_y", "rjg_bolt_len", "rjg_x", "0 mm", "bolt_d")
        sk, fx, down = xz_sketch("hw_rear_nut", "rjg_nut_y0")
        h, c2 = "nut_af / 2", "nut_af / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(fx(f"rjg_x + ({a})"), sk._fz(f"({b})")) for b, a in pts])
        self.done(sk)
        self.extrude(hw, sk.profiles.item(0), NEW, dist=up(down, "nut_m"), name="hw_rear_nut")
        # front joint (r53): DIN 7984 M6 x 30 up from the underside; washer and disc spring on the tail, nut above it
        hw_y("front_washer", "fjv_tail_y - washer_t", "washer_t", "fjv_x", "0 mm", "washer_d", "6.4 mm")
        hw_y("front_disc", "fjv_head_y", "disc_h", "fjv_x", "0 mm", "disc_d", "6.2 mm")
        hw_y("front_head", "fjv_head_y - act_head_h", "act_head_h", "fjv_x", "0 mm", "act_head_d")
        hw_y("front_shank", "fjv_head_y", "fjv_bolt_len", "fjv_x", "0 mm", "bolt_d")
        sk, fx, down = xz_sketch("hw_front_nut", "fjv_nut_y0")
        h, c2 = "nut_af / 2", "nut_af / 2 / (2 * cos(30 deg))"
        pts = [("0 mm", f"-2 * {c2}"), (h, f"-{c2}"), (h, c2), ("0 mm", f"2 * {c2}"), (f"-{h}", c2), (f"-{h}", f"-{c2}")]
        self.poly(sk, [(fx(f"fjv_x + ({a})"), sk._fz(f"({b})")) for b, a in pts])
        self.done(sk)
        self.extrude(hw, sk.profiles.item(0), NEW, dist=up(down, "nut_m"), name="hw_front_nut")
        # bungee clamp (r62): two DIN 7984 M5 x 20 through the bar into ISO 4032 M5 nuts on the harness face
        if BUTT_TYPE == 2:      # the skeleton has no clamp (r62)
            bxbar = "bungee_x - bcp_conv - bcp_bar_w / 2 - 1 mm"
            for part, d0, d1, dia in (("head", "bcp_cbore - cap_head_h", "bcp_cbore", "cap_head_d"),
                                      ("shank", "bcp_cbore", "bcp_cbore + bcp_bolt_len", "5 mm")):
                sk = self.sketch(f"hw_bungee_{part}", skin_pl)
                for sg in ("+", "-"):
                    self.circle(sk, bxbar, f"bungee_y {sg} bcp_bolt_dy", dia)
                self.done(sk)
                zcut(hw, sk, d0, d1, f"hw_bungee_{part}", op=NEW)
            sk = self.sketch("hw_bungee_nuts", skin_pl)
            for sg in ("+", "-"):
                hexagon(sk, bxbar, f"bungee_y {sg} bcp_bolt_dy", "m5_nut_af")
            self.done(sk)
            zcut(hw, sk, "bcp_nut_z", "bcp_nut_z + m5_nut_m", "hw_bungee_nuts", op=NEW)
        # bedding pillars (aluminium tube) under both action bolts, and the two DIN 7984 M6 x 25 bedding bolts
        for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
            hw_y(f"{nm}_pillar", f"{fd} + act_cbore", "act_pillar_len", x, "0 mm", "act_pillar_d", "act_pillar_id")
        for nm, x in (("front", "act_screw_front_x"), ("rear", "act_screw_rear_x")):
            hw_y(f"{nm}_bed_head", f"{fd} + act_cbore - act_head_h", "act_head_h", x, "0 mm", "act_head_d")
            hw_y(f"{nm}_bed_shank", f"{fd} + act_cbore", "act_bolt_len - 0.5 mm", x, "0 mm", "act_screw_d")

        if FUSE_BLOCK:
            self.combine((main, body("main")), [(blk, body("block"))], JOIN, "lower_unit_fused", keep=False)
        if FUSE_ACTION:
            self.combine((main, body("main")), [(act, body("action"))], JOIN, "action_cradle_fused", keep=False)
        if FUSE_HANDSTOP:
            self.combine((fore, body("fore")), [(hs, body("hstop"))], JOIN, "hand_stop_fused", keep=False)
        self.colour(occs)
        occs["rear_alt"].isLightBulbOn = False      # r58: the other butt is kept, hidden (not exported or rendered)
        return occs

    def spare_rounds(self, butt, CUT):
        """Spare rounds (Darren 2026-12-04, r58; were six in the underside, #11, #20, then on the main body's marking side
        in r56/r57): one horizontal row of round_count .22 LR bores in the swept-fork butt's comb, on the side away from
        the cheek (round_side). Every bore leans round_tilt going in (-X, toward the butt plate here), so a round settles
        into it when the rifle is carried muzzle up. Snug bore with a rim lip at the mouth that grips the case."""
        side = 1 if self.d.userParameters.itemByName("round_side").value > 0 else -1
        t = self.um.evaluateExpression("round_tilt", "deg")
        d = (-math.sin(t), 0.0, -side * math.cos(t))                     # bore axis, going in
        pl = None
        for sgn in (1, -1):
            inp = self.root.constructionPlanes.createInput()
            inp.setByAngle(self.root.yConstructionAxis, self.vi(f"{sgn} * round_tilt"), self.root.xYConstructionPlane)
            pl = self.root.constructionPlanes.add(inp)
            n = pl.geometry.normal
            if abs(n.x * d[0] + n.y * d[1] + n.z * d[2]) > 0.999:
                break
            pl.deleteMe()
            pl = None
        if pl is None:
            raise RuntimeError("spare_rounds: no construction plane square to the bore axis")
        pl.name = "round_axis_plane"
        cands = {"0": 0.0, "1": 1.0, "-1": -1.0, "cos(round_tilt)": math.cos(t), "-cos(round_tilt)": -math.cos(t),
                 "sin(round_tilt)": math.sin(t), "-sin(round_tilt)": -math.sin(t)}

        def sym(v):
            for k_, c in cands.items():
                if abs(v - c) < 1e-6:
                    return k_
            raise RuntimeError(f"spare_rounds: coefficient {v} is not a tilt term")

        def lin(coef, x, y, z):
            terms = [f"({c}) * ({e})" for c, e in zip(coef, (x, y, z)) if c != "0"]
            return " + ".join(terms) or "0 mm"

        zs = f"cast_z + {side} * butt_w / 2"
        P = adsk.core.Point3D.create
        n_rounds = round(self.d.userParameters.itemByName("round_count").value)
        yc = "round_y0"
        lip_end = "round_lip_h + round_bore_d / 2 * tan(round_tilt)"     # a full lip ring even on the slant's deep side
        for r in range(n_rounds):
            # one sketch per bore: along the row each mouth centre sits at a different depth along the slanted axis
            xm = f"round_x0 - {r} * round_pitch"
            sk = self.sketch(f"round_bore_{r + 1}", pl)
            o = sk.modelToSketchSpace(P(0, 0, 0))
            if abs(o.x) > 1e-6 or abs(o.y) > 1e-6:
                raise RuntimeError("spare_rounds: sketch origin is off the model origin")
            ex = [sk.modelToSketchSpace(P(*v)) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1))]
            cu, cv = [sym(e.x) for e in ex], [sym(e.y) for e in ex]
            nv = sk.xDirection.crossProduct(sk.yDirection)
            cn = [sym(nv.x), sym(nv.y), sym(nv.z)]
            k = 1 if nv.x * d[0] + nv.y * d[1] + nv.z * d[2] > 0 else -1
            h = lin(cn, xm, yc, zs)
            self.circle(sk, lin(cu, xm, yc, zs), lin(cv, xm, yc, zs), "round_lip_d")
            self.circle(sk, lin(cu, xm, yc, zs), lin(cv, xm, yc, zs), "round_bore_d")
            self.done(sk)
            a_lip = math.pi * (self.ev("round_lip_d") / 2) ** 2
            lips = [pr for pr in self.profiles(sk) if abs(pr.areaProperties().area - a_lip) < 1e-4]
            if len(lips) != 1 or sk.profiles.count != 2:
                raise RuntimeError(f"spare_rounds: {sk.profiles.count} profiles, {len(lips)} lip discs")
            # mouth: lip_d from 3 mm outside the side face to lip_end
            self.extrude(butt, lips, CUT, start=f"({h}) + ({-3 * k} mm)", dist=f"{k} * ({lip_end} + 3 mm)",
                         name=f"round_mouth_{r + 1}")
            # bore: round_bore_d from lip_end to round_depth
            self.extrude(butt, self.profiles(sk), CUT, start=f"({h}) + {k} * ({lip_end})",
                         dist=f"{k} * (round_depth - ({lip_end}))", name=f"round_bore_{r + 1}")

    def marking(self, main, CUT):
        """Debossed athlete name (line 1) and club + configuration serial (line 2) on the main body's flat below the
        flute, mark_side. Viewed from -Z the XY sketch reads mirrored, so the text is flipped there."""
        import stock_params
        attrs = self.d.attributes
        text = {}
        for key, val in MARKING.items():
            a = attrs.itemByName(stock_params.MARK_ATTR_GROUP, key)
            text[key] = (val or (a.value if a else "")).strip()
        up = self.d.userParameters
        values = {up.item(i).name: up.item(i).value for i in range(up.count)}
        serial = stock_params.config_serial(values, text["athlete_name"], text["athlete_club"], STOCK_REVISION)
        attrs.add(stock_params.MARK_ATTR_GROUP, "serial", serial)
        attrs.add(stock_params.MARK_ATTR_GROUP, "revision", STOCK_REVISION)
        self.mark = {**text, "serial": serial, "revision": STOCK_REVISION}
        lines = [text["athlete_name"].upper(), "  \u00b7  ".join(t for t in (text["athlete_club"].upper(), serial) if t)]
        side = 1 if up.itemByName("mark_side").value > 0 else -1
        start = "body_width / 2 - mark_depth" if side > 0 else "-(body_width / 2) - 1 mm"
        x0, x1 = self.ev("mark_x0"), self.ev("mark_x1")
        h, gap, top = self.ev("mark_text_h"), self.ev("mark_gap"), self.ev("mark_top")
        P = adsk.core.Point3D.create
        for i, line in enumerate(lines):
            if not line:
                continue
            sk = self.sketch(f"marking_line_{i + 1}")
            y1 = top - i * (h + gap)
            inp = sk.sketchTexts.createInput2(line, h)
            inp.setAsMultiLine(P(x0, y1 - h, 0), P(x1, y1, 0), adsk.core.HorizontalAlignments.CenterHorizontalAlignment,
                               adsk.core.VerticalAlignments.MiddleVerticalAlignment, 0)
            inp.fontName = MARK_FONT
            inp.textStyle = adsk.fusion.TextStyles.TextStyleBold
            inp.isHorizontalFlip = side < 0
            st = sk.sketchTexts.add(inp)
            self.done(sk)
            bb = st.boundingBox
            if bb.minPoint.x < x0 - 1e-4 or bb.maxPoint.x > x1 + 1e-4:
                self.problems.append(f"marking line {i + 1} '{line}' is {(bb.maxPoint.x - bb.minPoint.x) * 10:.0f} mm long, "
                                     f"over the {(x1 - x0) * 10:.0f} mm band")
            self.extrude(main, st, CUT, start=start, dist="mark_depth + 1 mm", name=f"marking_line_{i + 1}")

    def colour(self, occs):
        app = adsk.core.Application.get()
        lib = app.materialLibraries.itemByName("Fusion Appearance Library")
        rigid, dark = "Plastic - Matte (Gray)", "Plastic - Matte (Black)"
        # one colour for every rigid printed part, so the stock reads as one design; the small ASA parts differ
        names = {"rear": rigid, "rear_alt": rigid, "main": rigid, "fore": rigid, "action": rigid, "block": rigid, "hstop": rigid,
                 "ccover": dark}
        for key, name in names.items():
            a = lib.appearances.itemByName(name) if lib else None
            if a:
                occs[key].appearance = self.d.appearances.itemByName(a.name) or self.d.appearances.addByCopy(a, a.name)
        self.root.isSketchFolderLightBulbOn = False
        self.root.isConstructionFolderLightBulbOn = False


def report(design, occs, problems=(), log=print, notes=()):
    up = design.userParameters
    for key, occ in occs.items():
        if key == "hw":
            continue
        for b in occ.component.bRepBodies:
            bb = b.boundingBox
            size = [round((getattr(bb.maxPoint, a) - getattr(bb.minPoint, a)) * 10, 1) for a in "xyz"]
            log(f"{occ.component.name}: {b.name} valid={b.isValid} lumps={b.lumps.count} size_mm={size} "
                f"vol_cm3={b.volume:.0f} faces={b.faces.count}")
    log(f"hardware_bought: {occs['hw'].component.bRepBodies.count} bodies")
    for key in ("rear", "main", "fore", "block", "hstop", "ccover"):
        occ = occs[key]
        if not occ.component.bRepBodies.count:
            continue
        low = -min(b.boundingBox.minPoint.y for b in occ.component.bRepBodies) * 10
        log(f"{occ.component.name}: lowest point {low:.1f} mm below the bore")
    log(f"(MC 3.1.6.4 a: forestock depth incl. shelf, mag and guard <= {up.itemByName('ibu_depth_max').value * 10:.0f} mm; "
        "the standing block is part of the guard and counts; the butt hook does not)")
    bad = [f"{up.item(i).name} ({up.item(i).value * 10:.2f})" for i in range(up.count)
           if up.item(i).name.startswith("chk_") and up.item(i).value < -1e-7]
    log("chk_* below zero: " + (", ".join(bad) if bad else "none"))
    for n in ("action_type", "lop", "lop_heel", "comb_top", "act_screw_front_x", "act_screw_rear_x", "act_cbore", "cradle_w",
              "rjg_x", "rjg_nut_y0", "rjg_head_y", "fjv_x", "fjv_nut_y0", "fjv_head_y", "bungee_x", "block_length",
              "block_position", "grip_round", "barrel_r", "bolt_clear_x", "chk_rear_plate"):
        q = up.itemByName(n)
        log(f"{n} = {q.value * 10:.2f} mm" if q else f"{n}: missing")
    tl = design.timeline
    errs = [f"{tl.item(i).name}: {tl.item(i).errorOrWarningMessage}" for i in range(tl.count)
            if tl.item(i).healthState != adsk.fusion.FeatureHealthStates.HealthyFeatureHealthState]
    log("timeline problems: " + ("; ".join(errs) if errs else "none"))
    log("skipped rounds: " + ("; ".join(problems) if problems else "none"))
    log("notes: " + ("; ".join(notes) if notes else "none"))


def _use_sling_type(design):
    """The fit record picks the sling (loader writes sling_type); SLING_TYPE in the environment overrides it."""
    global SLING_TYPE, _ST
    q = design.userParameters.itemByName("sling_type")
    if "SLING_TYPE" in os.environ or q is None or q.comment.startswith("[demo]"):
        return
    code = round(q.value)
    if code not in SLING_TYPES or code == SLING_TYPE:
        return
    SLING_TYPE, _ST = code, SLING_TYPES[code]
    for i, (name, unit, expr, comment) in enumerate(DEMO_PARAMS):
        if name in _ST:
            DEMO_PARAMS[i] = (name, unit, _ST[name], f"[demo] {_ST['label']} sling: " + comment.split(" sling: ", 1)[-1])
        elif name == "sling_type":
            DEMO_PARAMS[i] = (name, unit, str(code), comment.split("visible:")[0] + f"visible: {_ST['label']}; set SLING_TYPE before the build")


def run(_context: str):
    app = adsk.core.Application.get()
    design = adsk.fusion.Design.cast(app.activeProduct)
    if design.userParameters.itemByName("lop") is None:
        raise RuntimeError("Run fusion_load_params.py first.")
    _use_sling_type(design)
    b = Builder(design)
    occs = b.build()
    report(design, occs, b.problems, notes=b.notes + (["stale params left: " + ", ".join(b.stale)] if getattr(b, "stale", None) else []))
    m = getattr(b, "mark", None)
    print("marking: " + (f"{m['athlete_name']} | {m['athlete_club']} | serial {m['serial']} ({m['revision']})" if m else "none"))
