"""Atmospheric environment: standard atmosphere, radio refractivity, ducting
and a small radar link-budget helper.

The atmosphere model is the ICAO/ISO standard atmosphere (valid 0-20 km,
extended isothermally above).  Refractivity uses the Smith-Weintraub form

    N = 77.6 * P / T + 3.73e5 * e / T**2        [N-units]

with ``P`` the total pressure and ``e`` the water-vapour partial pressure in
hPa and ``T`` in kelvin.  This is the quantity that bends radar rays; a
negative gradient of modified refractivity ``M = N + 0.157*h`` traps energy
in a duct.

Rain / fog attenuation is deliberately not modelled here: use ITU-R P.676
(gases) and P.838/P.530 (rain) for engineering work, or pass measured
attenuation into :func:`radar_received_power`.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

R_DRY = 287.05287  # J/(kg K)
G0 = 9.80665
T0_K = 288.15
P0_PA = 101325.0
LAPSE = 0.0065
C0 = 299_792_458.0
KB = 1.380649e-23


@dataclass(frozen=True)
class Atmosphere:
    altitude_m: float
    temperature_K: float
    pressure_Pa: float
    density_kg_m3: float

    @property
    def temperature_C(self) -> float:
        return self.temperature_K - 273.15

    @property
    def sound_speed(self) -> float:
        return float(np.sqrt(1.4 * R_DRY * self.temperature_K))


def standard_atmosphere(altitude_m):
    """ICAO standard atmosphere at one or many altitudes (0-20 km accurate)."""
    h = np.asarray(altitude_m, dtype=float)
    h = np.maximum(h, 0.0)
    tropopause = 11000.0

    temp = np.where(h <= tropopause, T0_K - LAPSE * h, 216.65)
    # Clip the base: above ~44 km the troposphere formula would raise a
    # negative number to a fractional power (NaN + warning), even though the
    # np.where below selects the stratosphere branch there.
    p_trop = P0_PA * np.maximum(1.0 - LAPSE * h / T0_K, 1e-6) ** (G0 / (R_DRY * LAPSE))
    p_strat = 22632.06 * np.exp(-G0 * (h - tropopause) / (R_DRY * 216.65))
    pressure = np.where(h <= tropopause, p_trop, p_strat)
    density = pressure / (R_DRY * temp)
    return Atmosphere(h, temp, pressure, density)


def saturation_vapour_pressure_hpa(temp_c):
    """Magnus formula (liquid water), hPa."""
    t = np.asarray(temp_c, dtype=float)
    return 6.112 * np.exp(17.62 * t / (243.12 + t))


def water_vapour_pressure_hpa(temp_c, relative_humidity_pct):
    rh = np.clip(np.asarray(relative_humidity_pct, dtype=float), 0.0, 100.0)
    return rh / 100.0 * saturation_vapour_pressure_hpa(temp_c)


def refractivity_n_units(temp_c, pressure_hpa=1013.25, relative_humidity_pct=50.0):
    """Radio refractivity ``N = (n-1)*1e6`` in N-units."""
    temp_k = np.asarray(temp_c, dtype=float) + 273.15
    p = np.asarray(pressure_hpa, dtype=float)
    e = water_vapour_pressure_hpa(temp_c, relative_humidity_pct)
    return 77.6 * p / temp_k + 3.73e5 * e / temp_k**2


def refractive_index(temp_c=20.0, pressure_hpa=1013.25, relative_humidity_pct=50.0):
    return 1.0 + refractivity_n_units(temp_c, pressure_hpa, relative_humidity_pct) * 1e-6


def modified_refractivity_profile(
    altitude_m,
    surface_temp_c: float = 15.0,
    surface_rh_pct: float = 70.0,
    humidity_scale_height_m: float = 2000.0,
):
    """Profiles of T, p, N and M for a simple exponential humidity profile.

    Returns a dict of arrays with keys ``h``, ``temperature_C``, ``pressure_hPa``,
    ``N``, ``M``.
    """
    h = np.asarray(altitude_m, dtype=float)
    atm = standard_atmosphere(h)
    temp_c = atm.temperature_K - 273.15
    # Anchor the profile to the requested surface temperature, preserving the lapse rate.
    temp_c = temp_c + (surface_temp_c - (T0_K - 273.15))
    rh = surface_rh_pct * np.exp(-h / humidity_scale_height_m)
    pressure_hpa = atm.pressure_Pa / 100.0
    N = refractivity_n_units(temp_c, pressure_hpa, rh)
    M = N + 0.157 * h
    return {
        "h": h,
        "temperature_C": temp_c,
        "pressure_hPa": pressure_hpa,
        "N": N,
        "M": M,
    }


def find_ducts(altitude_m, modified_refractivity, min_thickness_m: float = 10.0):
    """Locate layers where ``dM/dh < 0`` (trapping / ducting).

    Returns a list of dicts ``{'start_m', 'end_m', 'thickness_m', 'min_gradient'}``.
    """
    h = np.asarray(altitude_m, dtype=float)
    M = np.asarray(modified_refractivity, dtype=float)
    grad = np.gradient(M, h)
    ducts = []
    inside = False
    start = 0.0
    for i, g in enumerate(grad):
        if g < 0 and not inside:
            inside, start = True, h[i]
        elif g >= 0 and inside:
            inside = False
            if h[i] - start >= min_thickness_m:
                ducts.append(
                    {
                        "start_m": float(start),
                        "end_m": float(h[i]),
                        "thickness_m": float(h[i] - start),
                        "min_gradient": float(np.min(grad[(h >= start) & (h <= h[i])])),
                    }
                )
    if inside and h[-1] - start >= min_thickness_m:
        ducts.append(
            {
                "start_m": float(start),
                "end_m": float(h[-1]),
                "thickness_m": float(h[-1] - start),
                "min_gradient": float(np.min(grad[h >= start])),
            }
        )
    return ducts


# ------------------------------------------------------------------ radar math
def wavelength(freq_hz):
    return C0 / np.asarray(freq_hz, dtype=float)


def doppler_hz(radial_velocity_mps, freq_hz):
    """Monostatic Doppler shift, positive for closing targets."""
    return 2.0 * np.asarray(radial_velocity_mps, dtype=float) * np.asarray(freq_hz) / C0


def radar_received_power(
    tx_power_w: float,
    antenna_gain_db: float,
    freq_hz: float,
    rcs_m2: float,
    range_m: float,
    system_losses_db: float = 0.0,
    attenuation_db: float = 0.0,
):
    """Classic radar equation ``Pr = Pt G^2 lambda^2 sigma / ((4pi)^3 R^4 L)``."""
    lam = C0 / freq_hz
    g = 10.0 ** (antenna_gain_db / 10.0)
    loss = 10.0 ** ((system_losses_db + attenuation_db) / 10.0)
    return tx_power_w * g**2 * lam**2 * rcs_m2 / ((4.0 * np.pi) ** 3 * range_m**4 * loss)


def thermal_noise_power(bandwidth_hz: float, noise_figure_db: float = 3.0, temp_k: float = 290.0):
    return KB * temp_k * bandwidth_hz * 10.0 ** (noise_figure_db / 10.0)


def radar_snr_db(
    tx_power_w: float,
    antenna_gain_db: float,
    freq_hz: float,
    rcs_m2: float,
    range_m: float,
    bandwidth_hz: float,
    noise_figure_db: float = 3.0,
    system_losses_db: float = 0.0,
    attenuation_db: float = 0.0,
):
    pr = radar_received_power(
        tx_power_w, antenna_gain_db, freq_hz, rcs_m2, range_m, system_losses_db, attenuation_db
    )
    pn = thermal_noise_power(bandwidth_hz, noise_figure_db)
    return 10.0 * np.log10(pr / pn)


def max_detect_range_m(
    tx_power_w: float,
    antenna_gain_db: float,
    freq_hz: float,
    rcs_m2: float,
    bandwidth_hz: float,
    snr_min_db: float = 13.0,
    noise_figure_db: float = 3.0,
    system_losses_db: float = 0.0,
    attenuation_db: float = 0.0,
):
    """Range at which SNR equals ``snr_min_db`` (invert the radar equation)."""
    snr = 10.0 ** (snr_min_db / 10.0)
    pn = thermal_noise_power(bandwidth_hz, noise_figure_db) * snr
    lam = C0 / freq_hz
    g = 10.0 ** (antenna_gain_db / 10.0)
    loss = 10.0 ** ((system_losses_db + attenuation_db) / 10.0)
    return (tx_power_w * g**2 * lam**2 * rcs_m2 / ((4.0 * np.pi) ** 3 * pn * loss)) ** 0.25
