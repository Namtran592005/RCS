"""Foldable 250 g class quad with the low-RCS shell.

This is a *concept* assembly: every part sits where it would on a flyable quad
and the mass budget closes under 250 g, but it is not a production design (no
tolerances, fastener callouts or wiring harness).

Folding
-------
There is none: the low-RCS shell wraps the frame and the electronics, so the
arms are fixed.  A shell that encloses the props and a folding mechanism
cannot both exist, and on this design the shell wins.

RCS trade-off
-------------
The earlier shell swallowed the motors and props in a "quiet box".  With the
arms fixed outside the shell, the arms, motors and props are exposed and will
scatter.  The shell still hides the electronics and the battery, the arm
slots and the belly are lined with the same absorber, and the low-RCS shaping
of the body is unchanged.

Camera
------
The FPV camera hangs under the nose on a 3-axis gimbal: yaw on a vertical
axis, roll on the optical axis, pitch on a horizontal axis.  Pitch has 180
degrees of travel (+-90), so the camera can look straight down to straight up
without touching the shell (minimum clearance 2.2 mm), plus +-90 yaw and
+-45 roll.

Layout (units mm, +X forward, +Y left, +Z up)
--------------------------------------------
* 2.5 inch props on a 123 mm motor diagonal, four 1204 motors.
* Carbon X-frame at z = 1..3, 30.5 x 30.5 AIO flight controller/ESC on top.
* 4S 450 mAh LiPo in the bottom hatch, 58 x 32 x 15, held by straps.
* Detailed FPV camera on a 3-axis gimbal (yaw / roll / pitch) under the nose:
  the pitch axis has 180 degrees of travel, so the camera can look straight
  down to straight up without touching the shell.  VTX above the stack, RX at
  the rear, both on standoffs.
* Antennas are real parts with bases through the shell: the VTX whip at the
  tail, two RX whips through the rear exits, pigtails from the boards.
* Low-RCS shell: superellipse planform (p = 1.3), lenticular section, thin
  1.2 mm nominal skin.  The inner surface takes the 3-layer absorber
  (graphite ~377 ohm/sq / 13 mm EVA / copper tape or foil).

Mass budget (estimates, grams)
-----------------------------
shell + absorber 34, frame 14, arm clamps 4, 4 motors 18, 4 props 8,
battery 4S 450 48, AIO 6.5, camera 4.5, VTX 5, RX 2, antennas 4,
buzzer/cap/straps/screws 9, landing pads 2  ->  about 159 g.  A 4S 650 mAh
pack (+16 g), an HD camera (+20 g) and a GPS (+5 g) bring it to about 200 g,
under the 250 g limit with margin.

Run from the project root:

    pwsh -File cad\\build.ps1
"""
from __future__ import annotations

import functools

import build123d as bd
import numpy as np

from cad import model
from drone_low_rcs import shell_body

# ------------------------------------------------------------------ palette
CARBON = "#24272c"
ALU = "#8d939c"
MOTOR_METAL = "#3a3f47"
PCB_GREEN = "#17603a"
PROP = "#151719"
BATTERY = "#1d2a44"
TPU = "#c46b2e"
LENS = "#0a0d12"
GLASS = "#27405a"
YELLOW = "#d8a516"
RED = "#b42025"

# (x, y, name) -- +X is the nose, +Y is left
MOTORS = [
    (50.0, 36.0, "FL"),
    (50.0, -36.0, "FR"),
    (-50.0, 36.0, "BL"),
    (-50.0, -36.0, "BR"),
]
ARM_ROOT_R = 30.0
ARM_LEN = float(np.hypot(50.0, 36.0)) - ARM_ROOT_R

GIMBAL_CENTER = (83.0, 0.0, -13.0)  # camera centre: pitch/roll axes cross here

CENTER = bd.Align.CENTER
MIN = bd.Align.MIN


def _part(shape, label: str, color: str):
    shape.label = label
    shape.color = color
    return shape


def _union(parts):
    return functools.reduce(lambda a, b: a + b, parts)


def _rod(p0, p1, radius: float):
    """Cylinder from p0 to p1 (wires, standoffs, antennas)."""
    a = bd.Vector(*p0)
    b = bd.Vector(*p1)
    d = b - a
    return bd.Plane(origin=a, z_dir=d) * bd.Cylinder(
        radius, d.length, align=(CENTER, CENTER, MIN)
    )


# ------------------------------------------------------------------- frame
def frame() -> bd.Part:
    """Central carbon plate with a fixed arm clamp at each diagonal."""
    pieces = [bd.Pos(0, 0, 2.0) * bd.fillet(bd.Box(40, 40, 2.0).edges(), 0.8)]
    for mx, my, _ in MOTORS:
        a = float(np.arctan2(my, mx))
        hx, hy = ARM_ROOT_R * np.cos(a), ARM_ROOT_R * np.sin(a)
        bridge = bd.Rot(Z=np.degrees(a)) * (bd.Pos(25.0, 0, 2.0) * bd.Box(16.0, 6.0, 1.6))
        clamp = bd.Pos(hx, hy, 2.0) * bd.Cylinder(4.2, 4.0)
        pieces += [bridge, clamp]
    return _part(_union(pieces), "frame_carbon", CARBON)


def frame_standoffs() -> bd.Part:
    rods = [_rod((sx * 12, sy * 12, 3.0), (sx * 12, sy * 12, 10.0), 1.2)
            for sx in (-1, 1) for sy in (-1, 1)]
    return _part(_union(rods), "frame_standoffs_m2", ALU)


def stack_standoffs() -> bd.Part:
    """Short posts AIO -> VTX and VTX -> RX so the boards are not floating."""
    rods = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            rods.append(_rod((sx * 11, sy * 8, 6.6), (sx * 11, sy * 8, 8.4), 0.8))
    for sy in (-1, 1):
        rods.append(_rod((-8, sy * 3, 10.0), (-8, sy * 3, 11.7), 0.8))
    return _part(_union(rods), "stack_standoffs", ALU)


# --------------------------------------------------------------- propulsion
def motor() -> bd.Part:
    s = bd.Cylinder(8.0, 1.5, align=(CENTER, CENTER, MIN))
    s += bd.Pos(0, 0, 1.5) * bd.Cylinder(6.2, 3.0, align=(CENTER, CENTER, MIN))
    s += bd.Pos(0, 0, 4.5) * bd.Cylinder(8.2, 5.0, align=(CENTER, CENTER, MIN))
    s += bd.Pos(0, 0, 4.5) * bd.Cylinder(8.6, 1.2, align=(CENTER, CENTER, MIN))
    s += bd.Pos(0, 0, 9.5) * bd.Cylinder(3.4, 1.2, align=(CENTER, CENTER, MIN))
    s += bd.Pos(0, 0, 9.5) * bd.Cylinder(1.5, 7.5, align=(CENTER, CENTER, MIN))
    return _part(s, "motor_1204", MOTOR_METAL)


def prop(spin: float = 1.0) -> bd.Part:
    hub = bd.Cylinder(4.0, 3.0, align=(CENTER, CENTER, MIN))
    profile = [(3.0, -4.0), (30.0, -2.2), (30.0, 2.2), (3.0, 4.0)]
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(x, y, 0) for x, y in profile], close=True))
    blade = bd.Rot(X=12.0 * spin) * bd.extrude(face, 0.7)
    return _part(hub + bd.Pos(0, 0, 1.5) * (blade + bd.Rot(Z=180) * blade), "prop_25in", PROP)


def arm(name: str) -> bd.Part:
    """One arm in world coordinates: tongue, clamp barrel, motor pad, motor, prop."""
    mx, my = next((x, y) for x, y, n in MOTORS if n == name)
    a = float(np.arctan2(my, mx))
    hx, hy = ARM_ROOT_R * np.cos(a), ARM_ROOT_R * np.sin(a)

    tongue_face = bd.Face(bd.Wire.make_polygon([
        bd.Vector(2.0, -4.0, 0), bd.Vector(ARM_LEN - 6.0, -5.0, 0),
        bd.Vector(ARM_LEN, -7.5, 0), bd.Vector(ARM_LEN, 7.5, 0),
        bd.Vector(ARM_LEN - 6.0, 5.0, 0), bd.Vector(2.0, 4.0, 0),
    ], close=True))
    tongue = bd.Pos(0, 0, -0.8) * bd.extrude(tongue_face, 1.6)
    barrel = bd.Pos(0, 0, 0) * bd.Cylinder(2.8, 1.8)
    pad = bd.Pos(ARM_LEN, 0, -0.9) * bd.Cylinder(8.5, 1.8, align=(CENTER, CENTER, MIN))

    m = bd.Pos(ARM_LEN, 0, 0.9) * motor()
    p = bd.Pos(ARM_LEN, 0, 17.7) * prop(spin=1.0 if name in ("FL", "BR") else -1.0)
    part = _union([tongue, barrel, pad, m, p])
    part = bd.Pos(hx, hy, 2.0) * bd.Rot(Z=np.degrees(a)) * part
    return _part(part, f"arm_{name}", CARBON)


# ---------------------------------------------------------------- avionics
def aio() -> bd.Part:
    pcb = bd.Box(30, 30, 1.6)
    holes = [bd.Pos(sx * 12, sy * 12, 0) * bd.Cylinder(1.05, 3.0)
             for sx in (-1, 1) for sy in (-1, 1)]
    pcb = pcb - _union(holes)
    chips = (
        bd.Pos(4, 5, 1.3) * bd.Box(5, 5, 1.0)
        + bd.Pos(-5, 6, 1.3) * bd.Box(4, 4, 1.0)
        + bd.Pos(6, -6, 1.4) * bd.Box(7, 5, 1.2)
    )
    usb = bd.Pos(-16.5, 0, 0.6) * bd.Box(4.0, 8.0, 2.8)
    return _part(pcb + chips + usb, "aio_fc_esc_305", PCB_GREEN)


def vtx() -> bd.Part:
    board = bd.Box(26, 20, 1.6)
    shield = bd.Pos(3, 0, 1.3) * bd.Box(12, 10, 1.0)
    ufl = bd.Pos(-10, -6, 1.2) * bd.Cylinder(1.8, 2.0)
    return _part(board + shield + ufl, "vtx_58ghz", PCB_GREEN)


def rx() -> bd.Part:
    board = bd.Box(14, 9, 1.4)
    chip = bd.Pos(0, 0, 1.0) * bd.Box(5, 4, 0.8)
    ufl = bd.Pos(-5, 0, 1.0) * bd.Cylinder(1.2, 1.5)
    return _part(board + chip + ufl, "rx_elrs_24ghz", PCB_GREEN)


# --------------------------------------------------------------- camera
def _camera_transform():
    return bd.Pos(*GIMBAL_CENTER)


def camera() -> bd.Part:
    """FPV camera body with side ears and a rear connector block."""
    body = bd.fillet(bd.Box(14, 16, 16).edges(), 1.2)
    ears = (
        bd.Pos(0, 8.8, 0) * bd.Rot(X=90) * bd.Cylinder(5.0, 1.8)
        + bd.Pos(0, -8.8, 0) * bd.Rot(X=90) * bd.Cylinder(5.0, 1.8)
    )
    connector = bd.Pos(-5.0, 0, 7.5) * bd.Box(4.0, 6.0, 1.5)
    return _part(_camera_transform() * (body + ears + connector), "camera_fpv", PCB_GREEN)


def camera_lens() -> bd.Part:
    """Lens barrel, focus ring, front collar and hood along the optical axis."""
    axis = bd.Rot(Y=90)
    barrel = bd.Pos(7.0, 0, 0) * axis * bd.Cylinder(4.6, 5.5, align=(CENTER, CENTER, MIN))
    focus = bd.Pos(8.5, 0, 0) * axis * bd.Cylinder(5.0, 0.9, align=(CENTER, CENTER, MIN))
    collar = bd.Pos(12.5, 0, 0) * axis * bd.Cylinder(5.4, 1.2, align=(CENTER, CENTER, MIN))
    hood = bd.Pos(13.7, 0, 0) * axis * bd.Cylinder(5.8, 1.2, align=(CENTER, CENTER, MIN))
    part = _camera_transform() * (barrel + focus + collar + hood)
    return _part(part, "camera_lens", LENS)


def camera_glass() -> bd.Part:
    glass = bd.Pos(14.4, 0, 0) * bd.Rot(Y=90) * bd.Cylinder(4.0, 0.6, align=(CENTER, CENTER, MIN))
    return _part(_camera_transform() * glass, "camera_glass", GLASS)


# ------------------------------------------------------------------ gimbal
def gimbal_base() -> bd.Part:
    """Mount pad on the shell belly carrying the yaw motor."""
    pad = bd.Pos(60.0, 0, -6.0) * bd.Box(20.0, 16.0, 1.8)
    neck = bd.Pos(60.0, 0, -8.5) * bd.Cylinder(5.0, 5.0)
    return _part(pad + neck, "gimbal_base", CARBON)


def gimbal_yaw() -> bd.Part:
    """Yaw motor and the arm that carries the roll stage."""
    motor = bd.Pos(60.0, 0, -11.0) * bd.Cylinder(5.5, 4.0)      # z -13 .. -9
    arm = bd.Pos(64.5, 0, -13.0) * bd.Box(11.0, 8.0, 1.5)       # x 59 .. 70
    riser = bd.Pos(67.0, 0, -12.0) * bd.Box(2.0, 8.0, 3.0)      # z -13.5 .. -10.5
    return _part(motor + arm + riser, "gimbal_yaw", ALU)


def gimbal_roll() -> bd.Part:
    """Roll motor on the optical axis and the fork that holds the pitch stage."""
    motor = bd.Pos(66.0, 0, -13.0) * bd.Rot(Y=90) * bd.Cylinder(4.0, 4.0)  # x 64 .. 68
    yoke = bd.Pos(68.0, 0, -13.0) * bd.Box(2.0, 22.0, 2.0)                # x 67 .. 69
    arms = (
        bd.Pos(78.0, 11.0, -13.0) * bd.Box(18.0, 2.0, 2.0)                # x 69 .. 87
        + bd.Pos(78.0, -11.0, -13.0) * bd.Box(18.0, 2.0, 2.0)
    )
    return _part(motor + yoke + arms, "gimbal_roll", ALU)


def gimbal_pitch() -> bd.Part:
    """Pitch motor, opposite bearing and the cap: the camera turns here."""
    motor = bd.Pos(83.0, 10.0, -13.0) * bd.Rot(X=90) * bd.Cylinder(3.5, 4.0)
    bearing = bd.Pos(83.0, -10.0, -13.0) * bd.Rot(X=90) * bd.Cylinder(2.5, 3.0)
    cap = bd.Pos(83.0, 12.0, -13.0) * bd.Rot(X=90) * bd.Cylinder(2.0, 1.0)
    return _part(motor + bearing + cap, "gimbal_pitch", ALU)


# ------------------------------------------------------------------- power
def battery() -> bd.Part:
    body = bd.Pos(0, 0, -4.0) * bd.fillet(bd.Box(58, 32, 15).edges(), 2.5)
    return _part(body, "battery_4s_450", BATTERY)


def battery_label() -> bd.Part:
    return _part(bd.Pos(0, 0, 3.4) * bd.Box(40, 24, 0.6), "battery_label", "#c9c9c9")


def straps() -> bd.Part:
    a = bd.Pos(0, 0, 3.8) * bd.Box(62, 5, 0.8)
    b = bd.Pos(0, 0, 3.8) * bd.Box(5, 36, 0.8)
    c = bd.Pos(0, 0, -11.9) * bd.Box(62, 5, 0.8)
    return _part(a + b + c, "battery_straps", "#111111")


def xt30() -> bd.Part:
    return _part(bd.Pos(-32, 0, -5.0) * bd.Box(10, 7, 5), "xt30_connector", YELLOW)


def battery_leads() -> bd.Part:
    red = _rod((-28, 4, -4), (-32, 2, -5), 1.0) + _rod((-32, 2, -5), (-15, 8, 5.8), 0.8)
    black = _rod((-28, -4, -4), (-32, -2, -5), 1.0) + _rod((-32, -2, -5), (-15, -8, 5.8), 0.8)
    red.label, red.color = "battery_lead_pos", RED
    black.label, black.color = "battery_lead_neg", "#111111"
    return bd.Compound(children=[red, black], label="battery_leads")


def buzzer() -> bd.Part:
    return _part(bd.Pos(0, 15, 4.5) * bd.Cylinder(4.0, 3.0), "buzzer", "#101010")


def capacitor() -> bd.Part:
    return _part(bd.Pos(14, -10, 4.0) * bd.Rot(Y=90) * bd.Cylinder(3.5, 8.0),
                 "capacitor_35v", "#2a4d8f")


# --------------------------------------------------------------- antennas
def vtx_antenna() -> bd.Part:
    """Pigtail from the VTX u.fl to a bulkhead base at the tail, then the whip."""
    pigtail = (
        _rod((-7, -6, 10.4), (-25, -12, 9.5), 0.8)
        + _rod((-25, -12, 9.5), (-45, -8, 9.0), 0.8)
        + _rod((-45, -8, 9.0), (-58, -2, 9.0), 0.8)
    )
    base = bd.Pos(-62, 0, 9.0) * bd.Cylinder(4.0, 2.0)
    stem = _rod((-62, 0, 10.0), (-70, 0, 32.0), 1.2)
    cap = _rod((-70, 0, 32.0), (-73, 0, 41.0), 3.0)
    return _part(pigtail + base + stem + cap, "vtx_antenna_58ghz", "#202020")


def rx_antennas() -> bd.Part:
    """Two diversity whips through the rear shell exits, fed from the RX."""
    parts = []
    for sy in (-1, 1):
        pigtail = _rod((-8, sy * 3, 12.4), (-30, sy * 15, 4.0), 0.7) + _rod(
            (-30, sy * 15, 4.0), (-45, sy * 26, -5.0), 0.7
        )
        base = bd.Pos(-45, sy * 26, -9.0) * bd.Cylinder(2.0, 8.0)
        nut = bd.Pos(-45, sy * 26, 0.8) * bd.Cylinder(3.4, 1.6)
        whip = _rod((-45, sy * 26, -13.0), (-72, sy * 38, -4.0), 0.7)
        tip = _rod((-72, sy * 38, -4.0), (-76, sy * 41, -1.0), 1.6)
        parts.append(pigtail + base + nut + whip + tip)
    return _part(_union(parts), "rx_antennas", "#202020")


# ----------------------------------------------------------------- landing
def landing_pads() -> bd.Part:
    """TPU pads sunk into the shell underside, not floating under the motors."""
    pads = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * 28.0, sy * 18.0
            pads.append(
                bd.Pos(x, y, -6.5) * bd.Cylinder(2.0, 5.0)
                + bd.Pos(x, y, -10.5) * bd.Cylinder(5.0, 2.0)
            )
    return _part(_union(pads), "landing_pads", TPU)


# --------------------------------------------------------------- assembly
def build_assembly(include_shell: bool = True) -> bd.Compound:
    parts = []
    if include_shell:
        parts.append(shell_body())
    parts += [
        frame(), frame_standoffs(), stack_standoffs(),
        bd.Pos(0, 0, 5.8) * aio(), bd.Pos(3, 0, 9.2) * vtx(),
        bd.Pos(-8, 0, 12.4) * rx(),
        camera(), camera_lens(), camera_glass(),
        gimbal_base(), gimbal_yaw(), gimbal_roll(), gimbal_pitch(),
        buzzer(), capacitor(),
        battery(), battery_label(), straps(), xt30(), battery_leads(),
        vtx_antenna(), rx_antennas(), landing_pads(),
    ]
    for _, _, name in MOTORS:
        parts.append(arm(name))
    return bd.Compound(children=parts, label="drone_250g")


@model
def drone_250g():
    """Complete quadcopter with the low-RCS shell."""
    return build_assembly(include_shell=True)


@model
def drone_250g_open():
    """The quad without the shell, to inspect the internals."""
    return build_assembly(include_shell=False)


if __name__ == "__main__":
    drone_250g()
    drone_250g_open()
