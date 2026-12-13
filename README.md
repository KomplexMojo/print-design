# print-design

> **Academic use only. Any real use is at your own risk.** This stock design has not been tested, certified or approved for use on a real rifle. A printed stock can crack, break or come loose, which could injure people and damage an action and barrel worth around US$6,000. No warranty of any kind, no liability, not legal advice. Read [DISCLAIMER.md](DISCLAIMER.md) before printing, fitting or shooting. The biathlon stock is shared for academic study only.

Design 3D-printed parts with Claude and build123d, print them on a Bambu Lab H2S,
and feed what comes off the bed back into the next revision.

```
 ideate ──► design ──► slice ──► print ──► refine ─┐
 brief.md   part.py    Bambu     H2S       log.yaml │
    ▲       + checks   Studio CLI                   │
    └───────────────────────────────────────────────┘
```

| Stage | What happens | Where it runs | Command |
|---|---|---|---|
| Ideate | Turn an idea and your photos into `brief.md`: purpose, measured dimensions, fits, loads, acceptance criteria | anywhere | `printloop new <name>`, `printloop photo <name> IMG` |
| Design | Write `part.py` in build123d, build, read the printability report and preview | anywhere (cloud or local) | `printloop build <name>` |
| Slice | Slice the STLs with your H2S presets; get print time and grams | your machine | `printloop slice <name>` |
| Print | Open the sliced file in Bambu Studio and press **Print plate** | your machine | `printloop print <name>` |
| Refine | Log the result and measurements, then change params, geometry, fits or slicer settings and bump the revision | anywhere | `printloop log <name> ...` |

## First-time setup on your machine

1. Install [uv](https://github.com/astral-sh/uv) and Python 3.11+.
2. Clone this repo and install the CLI:
   ```
   git clone https://github.com/KomplexMojo/print-design.git
   cd print-design
   uv venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
   uv pip install -e .
   ```
3. Re-flatten the slicer presets from your installed Bambu Studio (this picks up your version and any user presets):
   ```
   printloop profiles
   ```
   `printer/profiles/` is not in git: the merged configs are copies of Bambu Studio's system profiles (AGPL-3.0), so run this once to generate them from your own install before slicing. To use your own presets, put their names in `printer/slicer.yaml` first.
4. Check slicing works:
   ```
   printloop build fit-gauge
   printloop slice fit-gauge
   ```
   If Bambu Studio isn't found, set `bambu_studio:` in `printer/slicer.yaml`.
5. Optional: Claude Code picks up `.mcp.json`, which starts [build123d-mcp](https://github.com/pzfreo/build123d-mcp) so Claude can render, measure and repair models while designing.

## Your first loop: calibrate fits

`designs/fit-gauge` is a plate with seven holes (0.05 to 0.40 mm clearance per side)
and a 10 mm pin. Print it, then log what you find, for example:

```
printloop log fit-gauge --result success \
  --measure pin_d=10.0:9.94 --measure hole_005=10.10:9.92 \
  --notes "press .05, snug .10, slide .20, loose .30"
```

The refine step copies those into `printer/h2s.yaml`, and every design that sizes
holes with `printloop.fits` picks them up on its next build.

## Photos

Send photos in the project chat or drop them in the repo with
`printloop photo <name> IMG... --caption "..."` (`--kind print` for photos of a finished print).
They are stored under `designs/<name>/photos/{ref,print}/` as JPEGs at most 2400 px wide,
upright, with EXIF metadata (including GPS location) removed, and captioned in
`photos/index.yaml`. iPhone HEIC files work. Put a ruler or calipers in the shot when a
dimension matters.

That keeps a typical photo around 300 to 800 KB, so plain git handles hundreds of them.
If the repo ever approaches 1 GB, move photos to Git LFS (`git lfs track "*.jpg"`).

## Fusion 360 fallback

Every build exports STEP next to the STL (`designs/<name>/out/<name>-r<N>.step`).
Open it in Fusion 360 to finish a part by hand; note in the brief that the design
left the parametric loop at that revision.

## Sending to the printer

Printing stays a deliberate, manual step: open the sliced `.gcode.3mf` in Bambu
Studio (`printloop print <name>`), check the plate preview, and press Print plate.
Sending directly over LAN would need LAN-only mode with the printer's access code
and is not set up.

## Licence

The stock and other printed designs are under [CERN-OHL-S-2.0](LICENSES/CERN-OHL-S-2.0.txt); the tools are under
[MIT](LICENSES/MIT.txt). [LICENSE.md](LICENSE.md) says which files are which, and
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) lists the tools this repository uses. Academic use only: see
[DISCLAIMER.md](DISCLAIMER.md) (added with the disclaimer change).
