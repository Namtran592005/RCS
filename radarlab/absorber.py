"""Multilayer radar-absorbing structures solved as transmission lines.

A stack is described from the *outer* (air) surface towards the backing:
``[ResistiveSheet(...), DielectricLayer(...), ...]``.  The backing is a metal
(PEC) by default, which is the usual radar-absorbing-material configuration.

Both polarisations and oblique incidence are supported.  Snell's law is
handled in the transverse-wavenumber form, so lossy layers and evanescent
waves are treated without special cases.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from scipy.optimize import differential_evolution

from .materials import C0, EPS0, ETA0, MU0, Medium


@dataclass(frozen=True)
class DielectricLayer:
    medium: Medium
    thickness_m: float


@dataclass(frozen=True)
class ResistiveSheet:
    """Infinitely thin shunt resistance in ohm/square."""

    ohms_per_square: float


Layer = DielectricLayer | ResistiveSheet


def _branch_kz(kz: np.ndarray) -> np.ndarray:
    """Pick the +z propagating / decaying branch for exp(j*w*t)."""
    return np.where(np.imag(kz) > 0, -kz, kz)


def reflectivity(
    freqs_hz,
    layers: list[Layer],
    theta_deg: float = 0.0,
    pol: str = "TE",
    temp_c: float = 20.0,
    backing: str = "PEC",
):
    """Complex reflection coefficient of the stack seen from air.

    ``freqs_hz`` may be a scalar or an array; the result has the same shape.
    ``pol`` is ``"TE"`` (perpendicular) or ``"TM"`` (parallel).
    """
    f = np.atleast_1d(np.asarray(freqs_hz, dtype=float))
    w = 2.0 * np.pi * f
    k0 = w / C0
    theta = np.deg2rad(theta_deg)
    kt = k0 * np.sin(theta)

    if pol.upper() == "TE":
        z0 = ETA0 / np.cos(theta)
    elif pol.upper() == "TM":
        z0 = ETA0 * np.cos(theta)
    else:
        raise ValueError("pol must be 'TE' or 'TM'")

    if backing.upper() == "PEC":
        zl = np.zeros_like(f, dtype=complex)
    elif backing.upper() == "FREE_SPACE":
        zl = np.full_like(f, z0, dtype=complex)
    else:
        raise ValueError("backing must be 'PEC' or 'free_space'")

    for layer in reversed(layers):
        if isinstance(layer, ResistiveSheet):
            if layer.ohms_per_square <= 0:
                raise ValueError("sheet resistance must be positive")
            rs = layer.ohms_per_square
            with np.errstate(divide="ignore", invalid="ignore"):
                zl = zl * rs / (zl + rs)
            continue
        if not isinstance(layer, DielectricLayer):
            raise TypeError(f"unsupported layer {layer!r}")
        if layer.thickness_m < 0:
            raise ValueError("layer thickness must be non-negative")

        eps = layer.medium.eps_r(f, temp_c)
        mu = layer.medium.mu_r(f, temp_c)
        kz = _branch_kz(np.sqrt((k0**2 * eps * mu - kt**2).astype(complex)))
        if pol.upper() == "TE":
            zc = w * MU0 * mu / kz
        else:
            zc = kz / (w * EPS0 * eps)
        t = np.tanh(1j * kz * layer.thickness_m)
        zl = zc * (zl + zc * t) / (zc + zl * t)

    gamma = (zl - z0) / (zl + z0)
    return gamma.reshape(np.shape(freqs_hz))


def absorbance(freqs_hz, layers, theta_deg=0.0, pol="TE", temp_c=20.0):
    """Fraction of incident power absorbed (PEC backing, no transmission)."""
    return 1.0 - np.abs(reflectivity(freqs_hz, layers, theta_deg, pol, temp_c)) ** 2


def reflection_loss_db(freqs_hz, layers, theta_deg=0.0, pol="TE", temp_c=20.0, floor_db=-120.0):
    gamma = np.abs(reflectivity(freqs_hz, layers, theta_deg, pol, temp_c))
    with np.errstate(divide="ignore"):
        rl = -20.0 * np.log10(gamma)
    return np.maximum(rl, floor_db)


def design_salisbury(f0_hz: float, spacer_eps_r: float = 1.0, sheet_ohms: float = ETA0):
    """Quarter-wave Salisbury screen with a 377 ohm/square sheet."""
    spacer = Medium(f"spacer_eps{spacer_eps_r:g}", eps_inf=spacer_eps_r)
    d = C0 / f0_hz / (4.0 * np.sqrt(spacer_eps_r))
    return [ResistiveSheet(sheet_ohms), DielectricLayer(spacer, d)]


def optimize_thicknesses(
    freqs_hz,
    angles_deg,
    template: list[Layer],
    pol: str = "TE",
    max_thickness_m: float = 0.03,
    min_thickness_m: float = 1e-4,
    seed: int = 0,
    maxiter: int = 250,
    popsize: int = 12,
    polish: bool = True,
):
    """Optimise the thickness of every dielectric layer in ``template``.

    The objective is the mean power reflectivity over the frequency/angle grid.
    Returns ``(best_layers, best_objective)``.
    """
    f = np.atleast_1d(np.asarray(freqs_hz, dtype=float))
    angles = np.atleast_1d(np.asarray(angles_deg, dtype=float))
    idx = [i for i, layer in enumerate(template) if isinstance(layer, DielectricLayer)]
    if not idx:
        raise ValueError("template has no dielectric layer to optimise")

    def build(x):
        layers = list(template)
        for i, thickness in zip(idx, x):
            layers[i] = replace(layers[i], thickness_m=float(thickness))
        return layers

    def objective(x):
        layers = build(x)
        total = 0.0
        for angle in angles:
            gamma = reflectivity(f, layers, angle, pol)
            total += np.mean(np.abs(gamma) ** 2)
        return total / len(angles)

    bounds = [(min_thickness_m, max_thickness_m)] * len(idx)
    result = differential_evolution(
        objective,
        bounds,
        seed=seed,
        maxiter=maxiter,
        popsize=popsize,
        tol=1e-8,
        polish=polish,
        workers=1,
    )
    return build(result.x), float(result.fun)


def optimize_sheets(
    freqs_hz,
    angles_deg,
    template: list[Layer],
    pol: str = "TE",
    min_ohms: float = 20.0,
    max_ohms: float = 2000.0,
    seed: int = 0,
    maxiter: int = 250,
):
    """Optimise every resistive sheet value in ``template`` (thickness fixed)."""
    f = np.atleast_1d(np.asarray(freqs_hz, dtype=float))
    angles = np.atleast_1d(np.asarray(angles_deg, dtype=float))
    idx = [i for i, layer in enumerate(template) if isinstance(layer, ResistiveSheet)]
    if not idx:
        raise ValueError("template has no resistive sheet")

    def build(x):
        layers = list(template)
        for i, ohms in zip(idx, x):
            layers[i] = ResistiveSheet(float(ohms))
        return layers

    def objective(x):
        layers = build(x)
        return float(np.mean([np.mean(np.abs(reflectivity(f, layers, a, pol)) ** 2) for a in angles]))

    result = differential_evolution(
        objective, [(min_ohms, max_ohms)] * len(idx), seed=seed, maxiter=maxiter, tol=1e-8, polish=True
    )
    return build(result.x), float(result.fun)
