"""Two-dimensional scattering widths (the 2-D analogue of RCS).

The exact eigenfunction series for a circular cylinder is implemented for
both a perfect conductor and a homogeneous lossy dielectric.  A 2-D
scattering width has units of metres; it is the width that would intercept
the same power per unit length as the target.

These solutions are also used as benchmarks for the FDTD solver.
"""
from __future__ import annotations

import numpy as np
from scipy.special import hankel2, jv

C0 = 299_792_458.0


def _nmax(ka: float) -> int:
    return int(np.ceil(ka + 10.0 + 4.0 * ka ** (1.0 / 3.0)))


def _derivative_jv(n, z):
    """d/dz J_n(z) by the recurrence J_n' = J_{n-1} - n/z J_n."""
    return jv(n - 1, z) - n / z * jv(n, z)


def _derivative_hankel2(n, z):
    """d/dz H_n^(2)(z) by the recurrence H_n' = H_{n-1} - n/z H_n."""
    return hankel2(n - 1, z) - n / z * hankel2(n, z)


def _far_field(coefficients, orders, angles_rad):
    """Far-field amplitude ``sum_n B_n j^n exp(j n phi)``.

    The incident wave is ``exp(-j k x)`` (propagating towards +x with the
    ``exp(+j omega t)`` convention used throughout the package), so the
    incident expansion carries ``(-j)^n``.
    """
    jn = np.exp(0.5j * np.pi * orders)
    phase = np.exp(1j * np.outer(np.asarray(angles_rad, dtype=float), orders))
    return phase @ (coefficients * jn)


def _incident_phase(orders):
    return np.exp(-0.5j * np.pi * orders)


def _pec_coefficients(radius_m, freq_hz):
    k = 2.0 * np.pi * freq_hz / C0
    x = k * radius_m
    nmax = _nmax(x)
    n = np.arange(-nmax, nmax + 1)
    jn = _incident_phase(n)
    b = -jn * jv(n, x) / hankel2(n, x)
    return k, n, b


def _dielectric_coefficients(radius_m, freq_hz, eps_r, mu_r=1.0):
    k = 2.0 * np.pi * freq_hz / C0
    x = k * radius_m
    m = np.sqrt(complex(eps_r) * complex(mu_r))
    if abs(m) * x > 500.0:
        raise ValueError(
            "dielectric cylinder series is inaccurate for |m|*k*a > 500; "
            "use the PEC model for conductors"
        )
    nmax = _nmax(abs(m) * x) + _nmax(x)
    n = np.arange(-nmax, nmax + 1)
    jn = _incident_phase(n)
    jx, jmx = jv(n, x), jv(n, m * x)
    djx, djmx = _derivative_jv(n, x), _derivative_jv(n, m * x)
    hx, dhx = hankel2(n, x), _derivative_hankel2(n, x)
    ratio = m / mu_r
    num = jn * (ratio * jx * djmx - djx * jmx)
    den = dhx * jmx - ratio * hx * djmx
    return k, n, num / den


def _width(k, n, b, angles_rad):
    f = _far_field(b, n, angles_rad)
    return 4.0 / k * np.abs(f) ** 2


def pec_cylinder_scattering_width(radius_m: float, freq_hz: float, angles_rad):
    """Exact TMz (E parallel to the cylinder axis) scattering width."""
    k, n, b = _pec_coefficients(radius_m, freq_hz)
    return _width(k, n, b, angles_rad)


def dielectric_cylinder_scattering_width(
    radius_m: float,
    freq_hz: float,
    eps_r: complex,
    angles_rad,
    mu_r: complex = 1.0,
):
    """Exact TMz scattering width of a homogeneous circular dielectric cylinder."""
    k, n, b = _dielectric_coefficients(radius_m, freq_hz, eps_r, mu_r)
    return _width(k, n, b, angles_rad)


def pec_cylinder_total_width(radius_m: float, freq_hz: float) -> float:
    """Total scattering width from the sum over modes, ``(4/k) sum |B_n|^2``."""
    k, _, b = _pec_coefficients(radius_m, freq_hz)
    return float(4.0 / k * np.sum(np.abs(b) ** 2))


def dielectric_cylinder_total_width(radius_m: float, freq_hz: float, eps_r: complex, mu_r=1.0) -> float:
    k, _, b = _dielectric_coefficients(radius_m, freq_hz, eps_r, mu_r)
    return float(4.0 / k * np.sum(np.abs(b) ** 2))


def scattering_width_db(width_m, ref_m: float = 1.0):
    """Convert a scattering width to dB relative to ``ref_m``."""
    return 10.0 * np.log10(np.maximum(width_m, 1e-30) / ref_m)
