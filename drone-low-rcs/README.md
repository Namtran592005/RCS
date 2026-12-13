**English** · [Tiếng Việt](README-vi.md)

# drone low RCS

A flying-wing UAV drone concept, with one jet engine in the
tail. The CAD is only the aerodynamic outer shell; the radar/IR study is what
the sandbox can honestly say about its survivability.

![flying wing](output/flying_wing.png)

## CAD

| Path | Content |
|---|---|
| `cad/flying_wing.py` | the shell: blended wing body, dorsal inlet, engine body, shielded exhaust |
| `cad/build.ps1` | build the model and print the viewer link |
| `output/flying_wing.png` | iso render |
| `output/flying_wing_top.png` | planform |
| `output/flying_wing_side.png` | profile |

Dimensions built: **12.5 m long x 18.9 m span x 1.9 m thick**. The CAD contract is millimetres, so the 12.5 m body is 12500 mm in
the model; the parameters in the script are written in metres and converted.

Needs `.cad-venv` at the project root (Python 3.13 with `cad[build123d]`):

```powershell
pwsh -File drone-low-rcs\cad\build.ps1
```

## Design

- **Blended flying wing**: no fuselage/wing junction and no vertical tail, so no
  classic corner reflector.
- **Cranked-kite planform**: leading edge swept ~48 degrees inboard and ~39
  degrees outboard; trailing edge swept forward.
- **Long engine body**: the centre body runs past the wing trailing edge to the
  exhaust, because it houses a full jet engine.
- **Dorsal inlet** on top of the engine body, so the engine face is hidden from
  the ground.
- **Shielded exhaust** at the tail, above the wing plane and flattened, so a
  ground-based IR sensor sees the wing underside, not the nozzle.
- **Sensor facet** on the nose upper surface.
- Absorber: the same graphite / EVA / copper-tape stack as the flycam (see
  [`flycam-low-rcs`](../flycam-low-rcs/README.md)), with the leading edges and
  inlet lip lined with RAM.

## Radar / IR study

```powershell
python drone-low-rcs\radar_study.py rain
python drone-low-rcs\radar_study.py altitude
python drone-low-rcs\radar_study.py ir
python drone-low-rcs\radar_study.py all
```

Charts land in `drone-low-rcs/output/`.

### Parameters

| Item | Value |
|---|---|
| Radar under test | X-band fighter AESA: 10 kW, 35 dBi, 10 GHz, B_eff 1 kHz, NF 4 dB, L 6 dB |
| Long-range radar | 1 MW, 40 dBi, 10 GHz, B_eff 1 kHz, NF 4 dB, L 6 dB |
| Range | 200 km, SNR threshold 13 dB |
| Rain | ITU-R P.838 at 10 GHz, H pol (`k = 0.0122`, `alpha = 1.257`), rain layer 0-4 km, clear air 0.008 dB/km |
| Target RCS | 0.01 m2 design target (band 0.001-0.1 m2), an assumption, not a computed RCS |
| Horizon | 4/3 Earth, 6371 km radius |
| IR | MWIR 3-5 um, LWIR 8-12 um, Planck grey body; plume 900 K exit, 3 m mixing length |

### Results

Required RCS for a 200 km detection (dBsm):

| Rain [mm/h] | gamma [dB/km] | Fighter AESA | Long-range |
|---:|---:|---:|---:|
| 0 | 0.000 | 17.1 | -12.9 |
| 1 | 0.012 | 21.0 | -9.0 |
| 5 | 0.092 | 46.6 | 16.6 |
| 10 | 0.220 | 87.6 | 57.6 |
| 25 | 0.698 | 240.3 | 210.3 |
| 50 | 1.667 | 550.5 | 520.5 |

- With the 0.01 m2 target the margin is about **+37 dB** against the fighter
  radar and about **+7 dB** against the long-range radar in clear air; rain only
  increases the margin at X-band (attenuation helps the target, but it also
  kills the drone's own datalink).
- Altitude: a ground radar needs the drone above **2.35 km** to have line of
  sight at 200 km; below that the earth itself hides it. Above it the margin
  stays at 35-38 dB from 0.1 km to 15 km.
- Night changes nothing for radar. For IR the night sky (~250 K) is colder than
  the 290 K reference, so contrast is slightly higher, but a shielded exhaust
  shows the wing skin (293 K, +0.5 dB MWIR) instead of the nozzle (900 K,
  +35 dB).
- The plume cools fast: 900 K at the nozzle, 514 K at 3 m, 312 K at 10 m. IR
  atmospheric extinction (0.2 dB/km) is already 40 dB at 200 km, so IR is a
  short-range threat; the design answer is shielding and mixing, not range.
  With a point-source sensor (NETD 100 mK, IFOV 2 mrad, 0.1 dB/km, night sky)
  the apparent detection range is 43 km for the exposed nozzle, 57 km for the
  visible plume and 11 km for the shielded case where only the wing skin is
  seen.

### 3-D PO RCS of the CAD mesh

`rcs_study.py` runs physical optics over the tessellated CAD shell -- a real
3-D aspect sweep of the actual shape, not a canonical formula. The mesh is
exported from the CAD environment:

```powershell
.cad-venv\\Scripts\\python.exe drone-low-rcs\\cad\\export_mesh.py
python drone-low-rcs\\rcs_study.py
```

The mesh is 3590 triangles (5 mm tessellation). Monostatic PO at 10 GHz:

| Aspect | RCS |
|---|---|
| Nose-on (0 deg) | 46.3 dBsm (specular glint) |
| +-30 deg front sector, median | -4.4 dBsm (0.36 m2) |
| Broadside (90 deg) | 33.4 dBsm |
| All aspects, median | -4.4 dBsm |
| All aspects, min | -31.5 dBsm |

The front-sector PO median (0.36 m2) is above the 0.01 m2 design target: PO of
a clean PEC shape has no RAM and no edge treatment, and the glints at exact
specular aspects dominate. This is exactly the gap that absorbers and edge
alignment have to close -- the sandbox can size that gap, not prove the final
number.

![PO aspect sweep](output/rcs_aspect.png)

### Stealth budget: how low can the RCS go?

`stealth_study.py` turns RCS milestones into detection range. Range goes as the
fourth root of RCS, so shrinking it is expensive:

| Radar | RCS for a 1 km detection | RCS for 2 km |
|---|---:|---:|
| X-band fighter AESA | -77.5 dBsm | -65.5 dBsm |
| Long-range X-band (1 MW) | -107.5 dBsm | -95.5 dBsm |
| Short-range anti-drone (10 W, 20 dBi) | -18.5 dBsm | -6.5 dBsm |

A realistic treatment budget:

| Measure | dRCS | Basis |
|---|---:|---|
| PO baseline, front sector | -4.4 dBsm | computed (`rcs_study.py`) |
| RAM: 377 ohm sheet + 7.7 mm EVA on copper | -21.3 dB | computed (`radarlab.absorber`) |
| Planform edge alignment | -8 dB | assumed |
| Serrated / absorbing trailing edges | -4 dB | assumed |
| S-duct inlet + shielded exhaust | -8 dB | assumed |
| Gap, antenna and surface-current care | -6 dB | assumed |
| **Total** | **-51.7 dBsm** (6.8e-6 m2) | |

Detection range with that RCS:

| Radar | Range |
|---|---:|
| X-band fighter AESA | 4.4 km |
| Long-range X-band | 24.9 km |
| Short-range anti-drone | 0.15 km |

So against a capable X-band radar the drone is far below the 1-2 km goal only if
the radar is small: 1-2 km against the fighter radar needs another 14 dB (2 km)
or 26 dB (1 km) below the full budget -- beyond any known aircraft. Reaching
1-2 km against a real radar is not an RCS problem alone: it needs jamming,
terrain masking, or flying below the horizon (41 km at 100 m altitude).

![stealth range](output/stealth_range.png)

### Limits

The sandbox has no 3-D full-wave RCS solver: the airframe RCS is a stated target,
not computed here. The material and 2-D tools in `radarlab` can check the RAM
stack and the planform shaping, but a real number needs a 3-D EM solver or a
measurement. Rain attenuation is a single-frequency ITU-R approximation; the IR
model is grey-body band contrast with no sensor or background model. Treat the
tables as engineering estimates.

## Figures

| Planform | Profile |
|---|---|
| ![top](output/flying_wing_top.png) | ![side](output/flying_wing_side.png) |

| Rain at 200 km | Altitude margin | IR signature |
|---|---|---|
| ![rain](output/rain_200km.png) | ![altitude](output/altitude_margin.png) | ![ir](output/ir_signature.png) |

### Real atmosphere, 0.2-20 km, 100 m-200 km

`coverage` walks the ISA profile (temperature, pressure, density at each
altitude) and the full range sweep, with the radio horizon shaded out:

- ISA at 0.2 / 5 / 20 km: 13.7 / -17.5 / -56.5 C, 989 / 540 / 55 hPa,
  density 0.981 / 0.601 / 0.072 of sea level.
- Detection range of the X-band fighter AESA (SNR 13 dB):

| Altitude | PO front RCS (0.36 m2) | Design target (0.01 m2) | Target, rain 10 mm/h |
|---:|---:|---:|---:|
| 0.2 km | 56.9 km (horizon) | 26.8 km | 17.4 km |
| 5 km | 64.5 km | 26.9 km | 18.5 km |
| 20 km | 65.9 km | 27.2 km | 24.1 km |

Thin air high up barely changes the X-band range (the R^4 term dominates),
while rain cuts it by a third. The horizon limits low-altitude targets: at
0.2 km the radio horizon is 58 km, so a ground radar never sees the drone at
200 km below ~2.4 km altitude.

![coverage](output/coverage_map.png)

### IR versus altitude

MWIR detection range with the ISA profile, molecular (8 km scale height) and
aerosol (2 km) extinction, night sky 250 K:

| Altitude | Nozzle 900 K, 0.5 m2 | Plume at 3 m, 2 m2 | Shielded wing 293 K, 5 m2 |
|---:|---:|---:|---:|
| 0.2 km | 94.6 km | 62.4 km | 13.9 km |
| 5 km | 121.4 km | 73.7 km | 13.9 km |
| 20 km | 184.0 km | 94.6 km | 15.2 km |

Thin, cold air at altitude makes an unshielded hot source far more visible;
the shielded case stays at 14-15 km because the wing skin is near ambient.
That is the whole IR argument for hiding the exhaust behind the wing.

![ir altitude](output/ir_altitude.png)
