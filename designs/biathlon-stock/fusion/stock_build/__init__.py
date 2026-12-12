"""The biathlon stock's Fusion build, one module per part (README §20).

    params.py       every User Parameter the build writes, the variant presets and build switches
    outline.py      shared side-outline expressions (no Fusion calls)
    builder.py      Builder: sketch/extrude/fillet helpers, parameter writer, stage runner (partial rebuilds)
    skeleton.py     the shared side outline and its split lines
    rear_stock.py, main_body.py, forestock.py, hand_stop.py, lower_unit.py, action_cradle.py, bungee_clamp.py,
    hardware.py     one part each
    marking.py      name, club and serial on the main body
    option_b.py     option B: halves on the centre plane, joint tubes, cross bolts (OPTION_B switch)
    option_c.py     option C: aluminium backbone beams, their channels and screws (OPTION_C switch)
    assembly.py     cross-part cuts (hand stop nest, lower-unit pocket), fusing for print, colours

fusion_build_demo.py (next to this folder) is the script Fusion runs.
"""


def stages():
    """Every stage, in build order. Imported here so a module edit is picked up after the package is reloaded."""
    from . import (action_cradle, assembly, builder, bungee_clamp, forestock, hand_stop, hardware, lower_unit,
                   main_body, marking, option_b, option_c, rear_stock, skeleton)
    builder.STAGES[:] = [builder.Stage(m) for m in (skeleton, rear_stock, main_body, forestock, hand_stop, lower_unit,
                                                    action_cradle, bungee_clamp, hardware, marking, assembly, option_b,
                                                    option_c)]
    return builder.STAGES
