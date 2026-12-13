"""Low-RCS quadcopter shell -- concept model (build123d).

Shape rationale
---------------
* Lenticular, fully blended body: no flat vertical wall and no 90 degree
  dihedral/trihedral corner, so there is no classic corner-reflector return.
* Top and bottom surfaces slope away from the horizon, so the specular
  return of a horizontal radar goes up or down rather than straight back.
* The shell is the "quiet box": AIO, VTX, RX, camera and battery sit inside,
  and the inner surface takes the 3-layer absorber (graphite ~377 ohm/sq /
  EVA / copper tape or foil backing).
* Four arms leave through slots at the diagonals; the motors and the props
  stay outside the box, since a shell that encloses them cannot also fold.
* The 2.4/5.8 GHz antennas are kept outside the quiet box (rear slots below),
  because an absorber tuned near your own link band would eat the link too.

The shell is a thin lofted B-rep solid (1.2 mm nominal skin) with arm slots,
a camera window, a battery hatch, antenna exits and tail vents.  Units are
millimetres, +Z is up (text-to-cad's model contract).
"""
from __future__ import annotations

import numpy as np
import build123d as bd

from cad import model

# ------------------------------------------------------------------ parameters
BODY_L = 150.0      # x, nose to tail
BODY_W = 95.0       # y
TOP_H = 16.0        # z above the split line
BOT_H = 12.0        # z below
PLANFORM_P = 1.3    # superellipse exponent: 2 = ellipse, 1 = diamond
SKIN = 1.2          # nominal wall (layup is thinner: 0.3 mm skin + foam)
ARM_ANGLE_DEG = float(np.degrees(np.arctan2(36.0, 50.0)))  # keep in sync with drone_250g
SLOT_W, SLOT_H = 10.0, 5.0

SHELL_COLOR = "#5a6572"


def _section(z: float, inset: float = 0.0) -> bd.Face:
    """Pointed superellipse cross-section at height z.

    The planform is a superellipse (p = 1.3): a rounded diamond that keeps the
    specular lobe off the monostatic direction, unlike a blunt ellipse.
    """
    if z >= 0:
        f = max(0.06, (1.0 - (z / (TOP_H + 0.5)) ** 2)) ** 0.5
    else:
        f = max(0.06, (1.0 - (z / (BOT_H + 0.5)) ** 2)) ** 0.5
    ax = max(0.5 * BODY_L * f - inset, 1.0)
    ay = max(0.5 * BODY_W * f - inset, 1.0)
    t = np.linspace(0.0, 2.0 * np.pi, 48, endpoint=False)
    expo = 2.0 / PLANFORM_P
    xs = ax * np.sign(np.cos(t)) * np.abs(np.cos(t)) ** expo
    ys = ay * np.sign(np.sin(t)) * np.abs(np.sin(t)) ** expo
    wire = bd.Wire.make_polygon([bd.Vector(x, y, 0.0) for x, y in zip(xs, ys)], close=True)
    return bd.Plane.XY.offset(z) * bd.Face(wire)


def shell_body(skin: float = SKIN) -> bd.Solid:
    """Blended lenticular body with arm slots and a gimbal slot."""
    n = 18
    section_zs = [-BOT_H + (TOP_H + BOT_H) * i / n for i in range(n + 1)]
    outer = bd.loft([_section(z) for z in section_zs], ruled=True)
    inner_zs = [-BOT_H + skin + (TOP_H + BOT_H - 2 * skin) * i / (n - 2) for i in range(n - 1)]
    inner = bd.loft([_section(z, inset=skin) for z in inner_zs], ruled=True)
    body = outer - inner

    # folding-arm slots at the four diagonals
    for deg in (ARM_ANGLE_DEG, -ARM_ANGLE_DEG, 180 - ARM_ANGLE_DEG, 180 + ARM_ANGLE_DEG):
        slot = bd.Rot(Z=deg) * (bd.Pos(42.0, 0.0, 3.0) * bd.Box(52.0, SLOT_W, SLOT_H))
        body = body - slot

    # gimbal slot on the belly: the 3-axis camera mount passes through here
    slot = bd.Pos(60.0, 0.0, -7.0) * bd.Box(18.0, 16.0, 12.0)
    body = body - slot

    # battery hatch on the underside
    hatch = bd.Pos(0.0, 0.0, -BOT_H + 1.0) * bd.Box(64.0, 44.0, 6.0)
    body = body - hatch

    # antenna exits, outside the absorber box
    for sy in (-1, 1):
        slot = bd.Pos(-0.30 * BODY_L, sy * 26.0, -8.0) * bd.Cylinder(
            2.6, 18.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER)
        )
        body = body - slot

    # running-light / air vents at the tail
    for sy in (-1, 0, 1):
        vent = bd.Pos(-0.44 * BODY_L, sy * 10.0, 2.0) * bd.Cylinder(
            2.0, 10.0, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.CENTER)
        )
        body = body - vent

    body.label = "low_rcs_shell"
    body.color = SHELL_COLOR
    return body


@model
def drone_low_rcs():
    """The blended shell alone."""
    return shell_body()


if __name__ == "__main__":
    drone_low_rcs()
