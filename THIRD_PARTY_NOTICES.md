# Third-party notices

This repository does not bundle any third-party code. The tools below are installed separately by whoever runs the
build, and each keeps its own licence. Checked against each project's own LICENSE file in December 2026.

| Tool | Used for | Repository | Owner | Licence | Notes |
|---|---|---|---|---|---|
| build123d | CAD library the design is written in | https://github.com/gumyr/build123d | build123d project | Apache-2.0 | |
| OCP | Python bindings to OCCT | https://github.com/CadQuery/OCP | CadQuery | Apache-2.0 | |
| Open CASCADE Technology | Geometry kernel | https://github.com/Open-Cascade-SAS/OCCT | Open Cascade SAS | LGPL-2.1 with OCCT exception | Used unmodified as a shared library inside the OCP wheels. |
| ocp_viewer | 3D review viewer | https://github.com/bernhard-42/ocp_viewer | Bernhard Walter | Apache-2.0 | |
| ocp_vscode | Optional preview in the template | https://github.com/bernhard-42/vscode-ocp-cad-viewer | Bernhard Walter | Apache-2.0 | |
| trimesh | Mesh checks and export | https://github.com/mikedh/trimesh | Michael Dawson-Haggerty | MIT | |
| manifold3d | Mesh booleans | https://github.com/elalish/manifold | Emmett Lalish | Apache-2.0 | |
| scikit-image | Image analysis | https://github.com/scikit-image/scikit-image | scikit-image team | BSD-3-Clause | |
| Rtree | Spatial index | https://github.com/Toblerity/rtree | Toblerity | MIT | |
| Shapely | 2D geometry | https://github.com/shapely/shapely | Shapely contributors | BSD-3-Clause | Wheels carry GEOS (LGPL-2.1) as a shared library. |
| NumPy | Numerics | https://github.com/numpy/numpy | NumPy developers | BSD-3-Clause | |
| SciPy | Numerics | https://github.com/scipy/scipy | SciPy developers | BSD-3-Clause | |
| Matplotlib | Renders and plots | https://github.com/matplotlib/matplotlib | Matplotlib Development Team | Matplotlib licence (PSF-style) | |
| PyYAML | Settings files | https://github.com/yaml/pyyaml | YAML project | MIT | |
| Pillow | Images | https://github.com/python-pillow/Pillow | Jeffrey A. Clark and contributors | MIT-CMU | |
| pillow-heif | Reading HEIC photos | https://github.com/bigcat88/pillow_heif | Alexander Piskun | BSD-3-Clause (source), GPL-2.0 (binary wheels) | Optional. Do not bundle its wheels into a non-GPL package. |
| pytest | Tests | https://github.com/pytest-dev/pytest | pytest-dev | MIT | Development only. |
| Gmsh | Meshing for the FEA check | https://gitlab.onelab.info/gmsh/gmsh | C. Geuzaine and J.-F. Remacle | GPL-2.0-or-later with exception | Optional `fea` extra, imported by `fea_check.py` (MIT, GPL-compatible). Not bundled. |
| CalculiX (ccx) | FEA solver | https://github.com/Dhondtguido/CalculiX | Guido Dhondt and Klaus Wittig | GPL-2.0 | Run as a separate program. Not bundled. |
| homebrew-calculix | ccx install recipe | https://github.com/costerwi/homebrew-calculix | Carl Osterwisch | MIT | Named in install notes only. |
| BESO | Optional topology hints | https://github.com/calculix/beso | CalculiX community | LGPL-3.0 | Separate checkout, not copied here. |
| print-orientation | Optional advice on print positions (`orient_check.py`) | https://github.com/RawMechatronicsOrg/3d-printing-tools | Raw Mechatronics | MIT | Pinned to commit `8fd900e49b0f7b8c14b37d12182806ab6d49b06a`. Fetched on demand into `tools/third_party/` (ignored by git), checked by hash, run as a separate program. Its example parts are not fetched: two of them are CERN-OHL-S-2.0. |
| Bambu Studio | Slicer CLI | https://github.com/bambulab/BambuStudio | Bambu Lab | AGPL-3.0 | Run as a separate program. Its system profiles are not in this repository: `printloop profiles` merges them from the user's own install into `printer/profiles/` (ignored by git). |
| uv | Viewer environment | https://github.com/astral-sh/uv | Astral | Apache-2.0 or MIT | |

The Anschütz 1827F parts list used for the action interface sizes is J.G. Anschütz GmbH's own publicly available
document. It is not part of this repository (PDFs in `designs/biathlon-stock/reference/` are ignored) and is not covered
by this repository's licences.
