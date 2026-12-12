# Drawings

Fusion's API cannot create native drawings, so `make_drawings.py` builds A3 drawing sheets (PDF) from a build's STL
exports: visible-edge orthographic views, sections at the beam screws (hatched, hardware in blue), ordinate X
dimensions in the design frame, title block and notes. No Fusion rebuild needed.

    pip install trimesh shapely matplotlib scipy networkx rtree
    python3 make_drawings.py ../exports/oc6 oc6/option-c-oc6-drawings.pdf [png_dir]

Sheets: 1 assembly + parts table, 2 main body, 3 forestock, 4 rear stock, 5 beams, V-slot profile, bungee clamp.
