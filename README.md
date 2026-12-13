**English** · [Tiếng Việt](README-vi.md)

# RCS

A desktop radar / RF simulation sandbox: the `radarlab` library (materials,
atmosphere, multilayer absorbers, 2-D/3-D RCS, 2-D FDTD) and **two independent
demos**.

> A learning and relative-comparison tool. The material values in the library
> are representative numbers, not measured data.

## The two demos

### `demo/` -- pure reflection / RCS

Pure electromagnetics: materials, atmosphere, absorbers, canonical-target RCS,
2-D FDTD. Run `python demo\demo.py <section>`; the full description and the
parameters are in [demo/README.md](demo/README.md).

| Section | Content | Figure |
|---|---|---|
| `materials` | eps/mu, loss, skin depth vs frequency and temperature | ![](demo/output/demo_materials.png) |
| `environment` | atmosphere, refractivity, ducting, link budget | ![](demo/output/demo_environment.png) |
| `absorber` | Salisbury at 10 GHz, optimised 3-sheet Jaumann | ![](demo/output/demo_absorber.png) |
| `rcs` | Mie sphere, PO plate, exact 2-D cylinder | ![](demo/output/demo_rcs.png) |
| `fdtd` | 2-D FDTD validation + shaping + coating | ![](demo/output/demo_fdtd.png) |

### `flycam-low-rcs/` -- low-RCS flycam design

Low-RCS shell, 3-D CAD, renders, and the shell-material / radar-detection-range
study. Run `python flycam-low-rcs\drone_demo.py shell`; details are in
[flycam-low-rcs/README.md](flycam-low-rcs/README.md).

<p align="center">
  <img src="flycam-low-rcs/output/drone_250g.png" width="32%" alt="low-RCS flycam">
  <img src="flycam-low-rcs/output/drone_250g_open.png" width="32%" alt="flycam, shell removed">
  <img src="flycam-low-rcs/output/drone_low_rcs.png" width="32%" alt="flycam shell">
</p>

### `drone-low-rcs/` -- long-range flying wing

A flying-wing UAV drone concept with one tail engine, plus the
radar / IR survival study. Run `python drone-low-rcs\radar_study.py rain`;
details are in [drone-low-rcs/README.md](drone-low-rcs/README.md).


<p align="center">
  <img src="drone-low-rcs/output/flying_wing.png" width="32%" alt="flying-wing drone">
  <img src="drone-low-rcs/output/flying_wing_top.png" width="32%" alt="flying-wing planform">
  <img src="drone-low-rcs/output/flying_wing_side.png" width="32%" alt="flying-wing profile">
</p>

## The `radarlab` library

| Module | Content |
|---|---|
| `materials.py` | metals, dielectrics, soft magnetic materials, RAM; eps/mu vs frequency and temperature |
| `environment.py` | standard atmosphere, radio refractivity, ducting, radar link budget |
| `absorber.py` | multilayer transmission-line solver, Salisbury, Jaumann, thickness/sheet optimisation |
| `rcs2d.py` | exact 2-D circular-cylinder scattering (PEC and lossy dielectric) |
| `rcs3d.py` | PEC sphere (Mie), flat plate (PO), broadside cylinder (PO) |
| `po.py` | physical optics on triangle meshes: 3-D RCS of real CAD shapes |
| `ir.py` | Planck band radiance, plume mixing, IR extinction and detection range |
| `fdtd.py` | 2-D TMz FDTD + CPML + plane-wave TF/SF source |

## Layout

```
RCS/
  radarlab/          # simulation library
  tests/             # 34 pytest tests
  demo/              # pure RCS demo: demo.py, output/, README.md
  flycam-low-rcs/    # flycam: drone_demo.py, cad/, output/, README.md
  drone-low-rcs/     # flying wing: flying_wing.py CAD, radar_study.py, output/, README.md
```

## Install

Requires Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Run the tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

## Notes

Low-RCS physics is public knowledge in electromagnetics and radar engineering;
there are no "secrets" here. This sandbox is for trying things yourself and
understanding the trade-offs between frequency band, incidence angle, thickness,
mass and performance.

## License

Copyright (c) 2026 Namtran592005.

GNU General Public License v3.0 - see [LICENSE](LICENSE).
