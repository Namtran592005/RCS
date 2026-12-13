"""Material models for radar / RF simulations.

Conventions
-----------
* Time dependence ``exp(+j*omega*t)``.
* Complex relative permittivity ``eps = eps' - j*eps''`` for passive media.
* Frequency in Hz, temperature in degrees Celsius (20 C is the reference).
* ``sigma`` is a DC conductivity in S/m; a dielectric loss tangent is
  converted to an effective conductivity internally.

The library values are *representative* engineering numbers, not measured
data.  They are meant for relative comparisons and for exercising the
solvers.  Replace them with your own measurements for design work.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

C0 = 299_792_458.0
MU0 = 4e-7 * np.pi
EPS0 = 1.0 / (MU0 * C0**2)
ETA0 = np.sqrt(MU0 / EPS0)

T_REF_C = 20.0
T_REF_K = T_REF_C + 273.15


@dataclass(frozen=True)
class Relaxation:
    """One Debye-like relaxation term ``delta / (1 + j*w*tau)``."""

    delta: float
    tau_s: float
    activation_K: float = 0.0  # temperature shift of tau, in kelvin


@dataclass(frozen=True)
class Medium:
    """Frequency- and temperature-dependent homogeneous medium."""

    name: str
    eps_inf: float = 1.0
    mu_inf: float = 1.0
    sigma: float = 0.0
    tan_delta: float = 0.0
    debye_eps: tuple[Relaxation, ...] = ()
    debye_mu: tuple[Relaxation, ...] = ()
    drude_fp_hz: float | None = None
    drude_collision_hz: float = 0.0
    eps_temp_coeff: float = 0.0
    sigma_temp_coeff: float = 0.00393
    loss_temp_activation_K: float = 0.0
    note: str = ""

    # ------------------------------------------------------------------ optics
    def eps_r(self, freq_hz, temp_c: float = T_REF_C):
        """Complex relative permittivity at ``freq_hz`` and ``temp_c``."""
        f = np.asarray(freq_hz, dtype=float)
        w = 2.0 * np.pi * f
        temp_k = temp_c + 273.15

        eps = np.full(np.shape(w), self.eps_inf * (1.0 + self.eps_temp_coeff * (temp_c - T_REF_C)), dtype=complex)
        for term in self.debye_eps:
            tau = term.tau_s * np.exp(term.activation_K * (1.0 / temp_k - 1.0 / T_REF_K))
            eps = eps + term.delta / (1.0 + 1j * w * tau)

        if self.drude_fp_hz is not None:
            wp = 2.0 * np.pi * self.drude_fp_hz
            gamma = 2.0 * np.pi * self.drude_collision_hz
            denom = w**2 - 1j * w * gamma
            drude = np.zeros_like(eps)
            np.divide(wp**2, denom, out=drude, where=w > 0)
            eps = eps - drude

        if self.tan_delta:
            loss_scale = np.exp(self.loss_temp_activation_K * (1.0 / temp_k - 1.0 / T_REF_K))
            eps = eps - 1j * np.real(eps) * self.tan_delta * loss_scale

        sigma = self.sigma / (1.0 + self.sigma_temp_coeff * (temp_c - T_REF_C))
        cond = np.zeros_like(eps)
        np.divide(-1j * sigma, w * EPS0, out=cond, where=w > 0)
        return eps + cond

    def mu_r(self, freq_hz, temp_c: float = T_REF_C):
        """Complex relative permeability at ``freq_hz`` and ``temp_c``."""
        f = np.asarray(freq_hz, dtype=float)
        w = 2.0 * np.pi * f
        temp_k = temp_c + 273.15
        mu = np.full(np.shape(w), self.mu_inf, dtype=complex)
        for term in self.debye_mu:
            tau = term.tau_s * np.exp(term.activation_K * (1.0 / temp_k - 1.0 / T_REF_K))
            mu = mu + term.delta / (1.0 + 1j * w * tau)
        return mu

    # --------------------------------------------------------------- derived
    def refractive_index(self, freq_hz, temp_c: float = T_REF_C):
        return np.sqrt(self.eps_r(freq_hz, temp_c) * self.mu_r(freq_hz, temp_c))

    def loss_tangent(self, freq_hz, temp_c: float = T_REF_C):
        eps = self.eps_r(freq_hz, temp_c)
        return -np.imag(eps) / np.real(eps)

    def conductivity(self, temp_c: float = T_REF_C) -> float:
        return self.sigma / (1.0 + self.sigma_temp_coeff * (temp_c - T_REF_C))

    def skin_depth(self, freq_hz, temp_c: float = T_REF_C):
        """Classical skin depth in metres (``inf`` for a perfect insulator)."""
        sigma = np.asarray(self.conductivity(temp_c), dtype=float)
        mu = np.real(self.mu_r(freq_hz, temp_c))
        f = np.asarray(freq_hz, dtype=float)
        if np.all(sigma <= 0):
            return np.inf
        with np.errstate(divide="ignore", invalid="ignore"):
            delta = np.sqrt(2.0 / (2.0 * np.pi * f * MU0 * mu * sigma))
        return np.where(sigma > 0, delta, np.inf)


# --------------------------------------------------------------------- library
_LIBRARY: dict[str, Medium] = {}


def register(medium: Medium) -> Medium:
    _LIBRARY[medium.name] = medium
    return medium


def get(name: str) -> Medium:
    try:
        return _LIBRARY[name]
    except KeyError as exc:
        raise KeyError(f"unknown material {name!r}; available: {', '.join(sorted(_LIBRARY))}") from exc


def names() -> list[str]:
    return sorted(_LIBRARY)


VACUUM = register(Medium("vacuum"))
AIR = register(Medium("air", note="dry air; n-1 ~ 2.7e-4 at sea level"))
COPPER = register(Medium("copper", sigma=5.8e7, sigma_temp_coeff=0.00393))
ALUMINUM = register(Medium("aluminum", sigma=3.5e7, sigma_temp_coeff=0.00403))
STEEL = register(
    Medium("steel", sigma=5.0e6, sigma_temp_coeff=0.005, note="representative stainless/carbon steel")
)
TITANIUM = register(Medium("titanium", sigma=2.4e6, sigma_temp_coeff=0.0038))
SEAWATER = register(Medium("seawater", eps_inf=81.0, sigma=4.0, eps_temp_coeff=-0.003))
PTFE = register(Medium("ptfe", eps_inf=2.1, tan_delta=2e-4))
FR4 = register(Medium("fr4", eps_inf=4.4, tan_delta=0.02))
GLASS = register(Medium("glass", eps_inf=6.0, tan_delta=0.01))
RUBBER = register(Medium("rubber", eps_inf=2.6, tan_delta=0.005))
CARBON_FOAM = register(
    Medium(
        "carbon_foam",
        eps_inf=1.4,
        debye_eps=(Relaxation(2.0, 5e-12),),
        sigma=0.02,
        note="illustrative lossy foam for absorber studies",
    )
)
FERRITE = register(
    Medium(
        "ferrite",
        eps_inf=12.0,
        tan_delta=0.02,
        mu_inf=1.0,
        debye_mu=(Relaxation(20.0, 1e-10),),
        note="illustrative NiZn ferrite",
    )
)
CARBONYL_IRON = register(
    Medium(
        "carbonyl_iron",
        eps_inf=8.0,
        tan_delta=0.05,
        mu_inf=1.0,
        debye_mu=(Relaxation(8.0, 1e-11),),
        note="illustrative magnetic filler",
    )
)


def as_medium(value: str | Medium) -> Medium:
    """Accept either a library name or a :class:`Medium`."""
    return get(value) if isinstance(value, str) else value
