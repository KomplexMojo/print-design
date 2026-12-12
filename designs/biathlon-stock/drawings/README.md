# Drawings

`make_drawings.py` builds A3 drawing sheets (PDF) from a build's STL exports (`b123d/stock.py --out DIR`):
visible-edge orthographic views, sections at the beam screws (hatched, hardware in blue), ordinate X dimensions in the
design frame, title block and notes.

    pip install trimesh shapely matplotlib scipy networkx rtree
    python3 make_drawings.py ../b123d/out/b1 b1/option-c-b1-drawings.pdf [png_dir]

Sheets: 1 assembly + parts table, 2 main body, 3 forestock, 4 rear stock, 5 beams, V-slot profile, bungee clamp.
