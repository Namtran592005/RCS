"""Infrared signatures and detection: Planck band radiance, exhaust plumes,
atmospheric extinction and a point-source detection range.

The model is a grey-body estimate, not a sensor simulation:

* radiance from Planck's law, integrated over the MWIR (3-5 um) and LWIR
  (8-12 um) bands;
* the exhaust plume cools by turbulent mixing with ambient air
  (exponential decay with a mixing length);
* atmospheric extinction is a Beer-Lambert term in dB/km;
* the detection range uses the standard point-target contrast equation
  ``SNR = L_c A_s tau / (R^2 NETD Omega_ifov dL/dT)`` -- the target's contrast
  irradiance at the aperture against the noise-equivalent irradiance of a
  sensor with a given NETD and instantaneous field of view.

What is *not* modelled: spectral atmospheric bands (CO2/H2O lines), the
background (sky/ground) spectrum, emissivity of real surfaces, or the target's
own aerodynamic heating.  Treat the ranges as comparative.
"""
from __future__ import annotations

import numpy as np

PLANCK_H = 6.626_070_15e-34
PLANCK_C = 299_792_458.0
BOLTZMANN = 1.380_649e-23
STEFAN_BOLTZMANN = 5.670_374_419e-8

MWIR_UM = (3.0, 5.0)
LWIR_UM = (8.0, 12.0)

DB_PER_NEPER = 10.0 / np.log(10.0)


def planck_spectral_radiance(wavelength_m, temp_k):
    """Spectral radiance W / (m^2 sr m) of a black body at ``temp_k``."""
    lam = np.asarray(wavelength_m, dtype=float)
    temp = np.asarray(temp_k, dtype=float)
    with np.errstate(over="ignore", divide="ignore", invalid="ignore"):
        exponent = PLANCK_H * PLANCK_C / (lam * BOLTZMANN * temp)
        value = 2.0 * PLANCK_H * PLANCK_C**2 / lam**5 / np.expm1(exponent)
    return value


def band_radiance(temp_k: float, band_um=MWIR_UM, n: int = 400) -> float:
    """Black-body radiance integrated over a wavelength band, W/(m^2 sr)."""
    lam = np.linspace(band_um[0], band_um[1], n) * 1e-6
    spectral = planck_spectral_radiance(lam, temp_k)
    return float(np.sum(0.5 * (spectral[1:] + spectral[:-1]) * np.diff(lam)))


def d_band_radiance_dt(temp_k: float, band_um=MWIR_UM, dtemp: float = 0.5) -> float:
    """d(band radiance)/dT, W/(m^2 sr K)."""
    return (band_radiance(temp_k + dtemp, band_um) - band_radiance(temp_k - dtemp, band_um)) / (2 * dtemp)


def plume_temperature(distance_m, exit_k: float = 900.0, ambient_k: float = 290.0,
                      mixing_length_m: float = 3.0):
    """Exhaust jet temperature after turbulent mixing with ambient air."""
    x = np.asarray(distance_m, dtype=float)
    return ambient_k + (exit_k - ambient_k) * np.exp(-x / mixing_length_m)


def atmospheric_transmission_db(range_m, extinction_db_per_km: float) -> float:
    """Beer-Lambert transmission in dB (negative) over a range."""
    return -float(extinction_db_per_km) * np.asarray(range_m, dtype=float) / 1000.0


def detection_range_m(
    contrast_radiance: float,
    source_area_m2: float,
    netd_k: float,
    ifov_rad: float,
    band_um=MWIR_UM,
    background_k: float = 290.0,
    extinction_db_per_km: float = 0.1,
    snr_min: float = 5.0,
    max_range_m: float = 500e3,
) -> float:
    """Point-source IR detection range for a contrast radiance and area.

    ``contrast_radiance`` is the target radiance minus the background radiance
    in the band, ``source_area_m2`` the projected emitting area, ``netd_k`` the
    sensor noise-equivalent temperature difference and ``ifov_rad`` its
    instantaneous field of view.  Returns the range where SNR = ``snr_min``.
    """
    if contrast_radiance <= 0 or source_area_m2 <= 0:
        return 0.0
    noise_irradiance = netd_k * ifov_rad**2 * d_band_radiance_dt(background_k, band_um)
    if noise_irradiance <= 0:
        return 0.0
    alpha = extinction_db_per_km / DB_PER_NEPER / 1000.0  # nepers per metre
    rng = 1.0
    for _ in range(60):
        tau = np.exp(-alpha * rng)
        rng_new = np.sqrt(contrast_radiance * source_area_m2 * tau / (noise_irradiance * snr_min))
        rng_new = min(max(rng_new, 1.0), max_range_m)
        if abs(rng_new - rng) < 1e-3:
            rng = rng_new
            break
        rng = rng_new
    return float(rng)
