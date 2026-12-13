**English** · [Tiếng Việt](README-vi.md)

# demo -- pure RCS / reflection simulation

Pure electromagnetics on the `radarlab` library: materials, atmosphere,
multilayer absorbers, canonical-target RCS and 2-D FDTD. Not related to the
flycam design (see [`flycam-low-rcs`](../flycam-low-rcs/README.md)).

## Run

From the project root:

```powershell
python demo\demo.py materials
python demo\demo.py environment
python demo\demo.py absorber
python demo\demo.py rcs
python demo\demo.py fdtd
python demo\demo.py all        # everything; fdtd is the slowest
```

Each section prints its parameter tables to the console and saves one figure to
`demo/output/`.

## Sections

### materials

Survey of the material library at 10 GHz, 20 C: complex eps/mu, tan delta, skin
depth; plots of metal skin depth vs frequency, eps of lossy/dispersive materials
and the temperature effect.

![materials](output/demo_materials.png)

### environment

ICAO standard atmosphere, Smith-Weintraub radio refractivity, duct detection
from `M = N + 0.157h`, and a radar budget (SNR vs range for 3 RCS levels).

![environment](output/demo_environment.png)

### absorber

A Salisbury screen at 10 GHz and a 3-sheet Jaumann stack with quarter-wave
spacers optimised by differential evolution; reflection loss vs frequency at 0
and 30 degrees.

![absorber](output/demo_absorber.png)

### rcs

Canonical 3-D RCS (PEC sphere by the Mie series, PO flat plate, broadside
cylinder) and the exact 2-D scattering width of a circular cylinder (PEC and
lossy dielectric).

![rcs](output/demo_rcs.png)

### fdtd

2-D TMz FDTD + CPML + plane-wave TF/SF source: validation against the exact
cylinder solution, a 30 degree tilted plate (shaping) and a plate with a lossy
coating.

![fdtd](output/demo_fdtd.png)

## Main parameters

| Section | Parameters |
|---|---|
| `materials` | f = 10 GHz, 20 C; frequency sweep 0.1-300 GHz; temperature -50..250 C |
| `environment` | ICAO atmosphere 0-20 km; RH 0-100 %; duct with 500 m RH scale height; link budget 10 kW, 30 dBi, 10 GHz, 1 m2 target, 1 MHz, NF 3 dB |
| `absorber` | Salisbury f0 = 10 GHz, 377 ohm/sq sheet; Jaumann 3 sheets spaced lambda/4, band 8-12 GHz, angles 0/30 deg; differential-evolution optimisation |
| `rcs` | f = 10 GHz; PEC sphere ka = 0.01..31.6; 2-D cylinder a = lambda/2 |
| `fdtd` | f0 = 10 GHz, dx = lambda/25 = 1.2 mm, 240x240 grid, CPML 12 cells, 1200 steps, probe circle r = lambda, 180 probes |

Note: the material data in the library are representative values, not measured
data.
