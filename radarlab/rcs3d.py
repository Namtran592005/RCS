"""Three-dimensional RCS estimates for canonical targets.

* ``pec_sphere_rcs`` -- exact Mie series for a perfectly conducting sphere
  (converges to the Rayleigh and optical limits, both checked in the tests).
* ``flat_plate_rcs`` -- physical-optics plate, including the angular sinc
  roll-off.
* ``cylinder_broadside_rcs`` -- broadside physical-optics cylinder.

All values are monostatic RCS in square metres.
"""
from __future__ import annotations

import numpy as np
from scipy.special import spherical_jn, spherical_yn

C0 = 299_792_458.0


def _riccati(n, x):
    """Riccati-Bessel psi_n(x) and xi_n(x) with their derivatives."""
    jn = spherical_jn(n, x)
    yn = spherical_yn(n, x)
    h2 = jn - 1j * yn
    psi = x * jn
    xi = x * h2
    dpsi = x * spherical_jn(n - 1, x) - n * jn
    dxi = x * (spherical_jn(n - 1, x) - 1j * spherical_yn(n - 1, x)) - n * h2
    return psi, xi, dpsi, dxi


def pec_sphere_rcs(radius_m: float, freq_hz: float) -> float:
    """Exact monostatic RCS of a PEC sphere (Mie series)."""
    k = 2.0 * np.pi * freq_hz / C0
    x = k * radius_m
    nmax = int(np.ceil(x + 4.0 * x ** (1.0 / 3.0) + 2.0))
    n = np.arange(1, nmax + 1)
    psi, xi, dpsi, dxi = _riccati(n, x)
    a = dpsi / dxi
    b = psi / xi
    s = 0.5 * np.sum((2 * n + 1) * (-1.0) ** n * (b - a))
    return float(4.0 * np.pi / k**2 * np.abs(s) ** 2)


def flat_plate_rcs(
    length_m: float,
    width_m: float,
    freq_hz: float,
    aspect_deg: float = 0.0,
) -> float:
    """Physical-optics RCS of a rectangular PEC plate.

    ``aspect_deg`` rotates the plate about the ``width`` axis away from
    broadside.  At 0 degrees this is the classic ``4*pi*A^2/lambda^2``.
    """
    lam = C0 / freq_hz
    area = length_m * width_m
    theta = np.deg2rad(aspect_deg)
    if np.isclose(np.cos(theta), 0.0):
        return 0.0
    u = 2.0 * np.pi * length_m * np.sin(theta) / lam
    sinc = 1.0 if np.isclose(u, 0.0) else np.sin(u) / u
    return float(4.0 * np.pi * area**2 / lam**2 * np.cos(theta) ** 2 * sinc**2)


def cylinder_broadside_rcs(radius_m: float, length_m: float, freq_hz: float) -> float:
    """Broadside RCS of a PEC cylinder (``2*pi*a*L^2/lambda``)."""
    lam = C0 / freq_hz
    return float(2.0 * np.pi * radius_m * length_m**2 / lam)


def rcs_db(rcs_m2, ref_m2: float = 1.0):
    """RCS in dB relative to ``ref_m2`` (dBsm for the default 1 m^2)."""
    return 10.0 * np.log10(np.maximum(rcs_m2, 1e-30) / ref_m2)
