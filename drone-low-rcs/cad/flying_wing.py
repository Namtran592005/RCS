"""Low-RCS flying-wing drone -- aerodynamic outer shell (build123d).

Concept UAV: about 18.9 m span, 11.6 m wing chord.  One large jet
engine is buried in a blended centre body that runs past the wing trailing
edge to the exhaust: big dorsal inlet on top, flattened exhaust at the tail,
shielded from below by the wing so a ground-based IR sensor sees the wing, not
the nozzle.  Only the aerodynamic outer shell is modelled -- no internals, no
landing gear, no actuators.

Units are millimetres (text-to-cad's model contract); the parameters below are
written in metres and converted with ``m()``.

Run from the project root:

    pwsh -File drone-low-rcs\\cad\\build.ps1
"""
from __future__ import annotations

import numpy as np
import build123d as bd

from cad import model

M = 1000.0  # metres -> millimetres


def m(value: float) -> float:
    return value * M


# ------------------------------------------------------------------ parameters
SPAN_M = 18.9
ROOT_CHORD_M = 11.6

# (y, leading-edge x, trailing-edge x, thickness ratio) in metres, half span.
STATIONS = [
    (0.00, 0.00, ROOT_CHORD_M, 0.135),
    (1.60, 1.70, 11.42, 0.130),
    (3.20, 3.50, 11.16, 0.120),
    (4.80, 5.30, 10.90, 0.110),
    (6.40, 6.90, 10.62, 0.100),
    (8.00, 8.10, 10.32, 0.090),
    (9.00, 8.80, 10.12, 0.080),
    (9.45, 9.05, 10.00, 0.070),
]

# Dorsal engine-body (fuselage) sections along x: (x, half-width, half-height,
# z-centre), all metres.  The body runs past the wing trailing edge to the
# exhaust, because it houses a full jet engine.
FUSELAGE = [
    (0.30, 0.80, 0.25, 0.10),
    (1.50, 1.60, 0.55, 0.15),
    (3.00, 2.20, 0.85, 0.20),
    (4.50, 2.40, 0.95, 0.20),
    (6.00, 2.30, 0.90, 0.15),
    (8.00, 2.00, 0.80, 0.10),
    (10.00, 1.60, 0.65, 0.05),
    (11.50, 1.30, 0.55, 0.00),
    (12.50, 0.90, 0.40, 0.00),
]

# Big dorsal inlet: oval duct on top of the engine body, opening forward.
INLET = dict(x=2.2, half_width=1.05, half_height=0.38, z=0.80, length=2.4)

# Shielded exhaust at the tail of the engine body (upper lip overhangs).
EXHAUST = dict(x=11.9, half_width=0.70, half_height=0.28, z=0.02, length=1.2)

COLOR = "#5a6572"


# --------------------------------------------------------------------- helpers
def _airfoil(le: float, chord: float, thickness_ratio: float, n: int = 40):
    """Closed NACA-00xx style section, points (x, z) in the chord plane."""
    u = 0.5 * (1.0 - np.cos(np.linspace(0.0, np.pi, n)))
    yt = 5.0 * thickness_ratio * (
        0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u**2 + 0.2843 * u**3 - 0.1036 * u**4
    )
    x = le + chord * u
    z = chord * yt
    return x, z


def _wing_section(y: float, le: float, te: float, thickness_ratio: float) -> bd.Face:
    x, z = _airfoil(m(le), m(te - le), thickness_ratio)
    upper = [bd.Vector(xi, m(y), zi) for xi, zi in zip(x, z)]
    lower = [bd.Vector(xi, m(y), -zi) for xi, zi in list(reversed(list(zip(x, z))))[1:-1]]
    points = upper + lower
    return bd.Face(bd.Wire.make_polygon(points, close=True))


def _ellipse_section(x: float, half_width: float, height: float, base_z: float,
                     n: int = 24) -> bd.Face:
    t = np.linspace(0.0, 2.0 * np.pi, n, endpoint=False)
    points = [
        bd.Vector(m(x), m(half_width) * np.cos(a), m(base_z) + m(height) * np.sin(a))
        for a in t
    ]
    return bd.Face(bd.Wire.make_polygon(points, close=True))


# ---------------------------------------------------------------------- shape
def flying_wing_shell() -> bd.Solid:
    """Blended flying-wing shell with a long engine body, big inlet and exhaust."""
    # wing: loft mirrored sections across the span
    sections = []
    for y, le, te, tc in reversed(STATIONS[1:]):
        sections.append(_wing_section(-y, le, te, tc))
    for y, le, te, tc in STATIONS:
        sections.append(_wing_section(y, le, te, tc))
    wing = bd.loft(sections, ruled=False)

    # engine body: long blended fuselage that runs past the wing TE
    body = bd.loft([_ellipse_section(x, w, h, z) for x, w, h, z in FUSELAGE], ruled=False)
    shape = wing + body

    # big dorsal inlet, opening forward over the engine body
    inlet = bd.Pos(m(INLET["x"]), 0, m(INLET["z"])) * bd.Rot(Y=90) * bd.extrude(
        bd.Ellipse(m(INLET["half_width"]), m(INLET["half_height"])), m(INLET["length"])
    )
    shape = shape - inlet

    # shielded exhaust through the tail of the engine body
    exhaust = bd.Pos(m(EXHAUST["x"]), 0, m(EXHAUST["z"])) * bd.Rot(Y=90) * bd.extrude(
        bd.Ellipse(m(EXHAUST["half_width"]), m(EXHAUST["half_height"])), m(EXHAUST["length"])
    )
    shape = shape - exhaust

    # sensor window: shallow facet on the nose upper surface
    window = bd.Pos(m(0.35), 0, m(0.30)) * bd.Rot(Y=35) * bd.Box(m(1.2), m(0.9), m(0.5))
    shape = shape - window

    shape.label = "flying_wing_shell"
    shape.color = COLOR
    return shape


@model
def flying_wing():
    """Aerodynamic shell of the low-RCS flying-wing UAV drone concept."""
    return flying_wing_shell()


if __name__ == "__main__":
    flying_wing()
