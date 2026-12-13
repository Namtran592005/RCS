**English** · [Tiếng Việt](README-vi.md)

# flycam low RCS

A ~250 g quad flycam concept with a low-RCS shell: superellipse planform
p = 1.3, lenticular section, 1.2 mm nominal skin; camera on a 3-axis gimbal.
The arms are fixed because the RCS shell wraps the frame, leaving no room for a
folding mechanism.

![drone 250 g](output/drone_250g.png)

## Layout

| Path | Content |
|---|---|
| `cad/drone_250g.py` | full assembly: `drone_250g`, `drone_250g_open` |
| `cad/drone_low_rcs.py` | the low-RCS shell alone: `drone_low_rcs` |
| `cad/build.ps1` | build the models and print viewer links |
| `drone_demo.py` | design study: `shell` (shell materials) and `altitude` (detection range) |
| `output/` | renders and charts |

## Run the CAD

Needs `.cad-venv` at the project root (Python 3.13 with `cad[build123d]`):

```powershell
pwsh -File flycam-low-rcs\cad\build.ps1
pwsh -File flycam-low-rcs\cad\build.ps1 -Model flycam-low-rcs\cad\drone_low_rcs.py
```

## Run the design study

```powershell
python flycam-low-rcs\drone_demo.py shell
python flycam-low-rcs\drone_demo.py altitude
python flycam-low-rcs\drone_demo.py all
```

Results are saved to `flycam-low-rcs/output/`.

## Size and mass

- Assembly: **177.4 x 121 x 63 mm**; shell **150 x 95 x 28 mm**, 1.2 mm nominal skin.
- Estimated mass ~159 g basic; with a 4S 650 mAh pack, an HD camera and GPS about
  200 g (under the 250 g limit).

## Design

- **Shaping**: superellipse p = 1.3, lenticular section, no 90 degree corners, so
  the specular return goes up or down instead of back to the radar. 2-D FDTD at
  10 GHz (same width): rectangle -4.8 dB m, ellipse -7.1 dB m, p = 1.35 -15.2 dB m,
  p = 1.2 -23.3 dB m.
- **Fixed arms**, motors on a 123 mm diagonal; four 2.5 inch props. The shell
  covers the frame, the electronics and the battery.
- **3-axis gimbal** under the nose: yaw (vertical axis) -> roll (optical axis) ->
  pitch (horizontal axis). Pitch turns **180 degrees (+-90)** without touching
  the shell (minimum clearance 2.24 mm), plus +-90 yaw and +-45 roll.
- **Antennas have bulkhead bases through the shell**: VTX at the tail, two RX
  antennas through the rear side holes, pigtails from the boards.
- **Absorbing coating**: graphite paint (or soft pencil) ~377 ohm/sq + EVA foam
  13.3 mm (5.8 GHz) / 7.7 mm (10 GHz) + copper tape as the reflecting backing.
  Copper tape is a conductor, so it only works as the backing layer.
- **More durable**: 50 um clear polyurethane over the graphite (loses ~0.8 dB) or
  carbon veil ~500 ohm/sq + 100 um epoxy.

## Shell material results (5.8 GHz, 13.3 mm foam, PEC backing)

| Outer layer | 0 deg | 30 deg | 45 deg |
|---|---:|---:|---:|
| Graphite paint 377 ohm/sq (current) | 21.1 | 22.5 | 13.4 dB |
| Graphite + 50 um PU clearcoat | 20.3 | 22.7 | 13.6 dB |
| Soft pencil 500 ohm/sq | 15.3 | 22.9 | 16.3 dB |
| Carbon veil 500 ohm/sq + epoxy | 14.7 | 23.4 | 17.7 dB |
| Copper tape as the outer layer | 0.0 | 0.0 | 0.0 dB |

## Figures

| Shell | Inside |
|---|---|
| ![shell](output/drone_low_rcs.png) | ![open](output/drone_250g_open.png) |

| Shell materials | Radar coverage |
|---|---|
| ![shell study](output/demo_drone_shell.png) | ![altitude](output/demo_altitude_radar.png) |

The model is a concept: no tolerances, no gimbal bearing/signal-wire detail, no
real kinematics.
