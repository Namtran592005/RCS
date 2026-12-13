"""Radar and IR survival study for the low-RCS flying-wing drone.

The sandbox has no 3-D full-wave RCS solver, so the airframe RCS is a stated
design target (front sector) and the study answers the system question:
*at 200 km, how much RCS would a radar need to see this drone, at several
altitudes, in rain, at night?*

* Radar: the radar equation from :mod:`radarlab.environment`, with rain
  attenuation from ITU-R P.838 (k R^alpha, X-band, horizontal polarisation)
  and a clear-air term.  Night is irrelevant to radar.
* IR: exhaust plume mixing plus Planck band radiance for the 3-5 and 8-12 um
  bands, against day, ground and night-sky backgrounds.  Night matters here.

Run from the project root:

    .venv\\Scripts\\python.exe drone-low-rcs\\radar_study.py rain
    .venv\\Scripts\\python.exe drone-low-rcs\\radar_study.py altitude
    .venv\\Scripts\\python.exe drone-low-rcs\\radar_study.py ir
    .venv\\Scripts\\python.exe drone-low-rcs\\radar_study.py all
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from radarlab import environment as env
from radarlab import ir

OUT = Path(__file__).resolve().parent / "output"

SNR_MIN_DB = 13.0
RANGE_M = 200e3
RAIN_HEIGHT_M = 4000.0
CLEAR_AIR_DB_PER_KM = 0.008
EARTH_RADIUS_M = 6371e3
K_FACTOR = 4.0 / 3.0

# Design target for the front sector, not a computed RCS (see the README).
RCS_TARGET_M2 = 0.01
RCS_BAND_M2 = (1e-3, 0.1)

RADARS = {
    "X-band fighter AESA": dict(
        tx_power_w=10e3, antenna_gain_db=35, freq_hz=10e9,
        bandwidth_hz=1e3, noise_figure_db=4.0, system_losses_db=6.0,
    ),
    "X-band long-range": dict(
        tx_power_w=1e6, antenna_gain_db=40, freq_hz=10e9,
        bandwidth_hz=1e3, noise_figure_db=4.0, system_losses_db=6.0,
    ),
}

RAIN_RATES = np.array([0.0, 1.0, 5.0, 10.0, 25.0, 50.0])


def _save(fig, filename: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"\nsaved {path}")


# ------------------------------------------------------------------ rain model
def rain_attenuation_db_per_km(rain_rate_mm_h: float) -> float:
    """Specific attenuation at 10 GHz (ITU-R P.838, H pol): k R^alpha."""
    if rain_rate_mm_h <= 0:
        return 0.0
    k, alpha = 0.0122, 1.257
    return k * float(rain_rate_mm_h) ** alpha


def rain_path_m(range_m: float, target_alt_m: float) -> float:
    """Length of the path inside the rain layer (0-4 km), ground radar."""
    if target_alt_m <= RAIN_HEIGHT_M:
        return range_m
    return range_m * RAIN_HEIGHT_M / target_alt_m


def two_way_attenuation_db(range_m: float, target_alt_m: float, rain_rate: float) -> float:
    gamma = rain_attenuation_db_per_km(rain_rate) + CLEAR_AIR_DB_PER_KM
    return 2.0 * rain_path_m(range_m, target_alt_m) / 1000.0 * gamma


def snr_db(radar: dict, rcs_m2: float, range_m: float, attenuation_db: float) -> float:
    return env.radar_snr_db(rcs_m2=rcs_m2, range_m=range_m,
                           attenuation_db=attenuation_db, **radar)


def required_rcs_m2(radar: dict, range_m: float, attenuation_db: float) -> float:
    """Target RCS that puts SNR exactly at the detection threshold."""
    snr_at_1 = snr_db(radar, 1.0, range_m, attenuation_db)
    return 10.0 ** ((SNR_MIN_DB - snr_at_1) / 10.0)


def radar_horizon_m(altitude_m: float) -> float:
    return float(np.sqrt(2.0 * K_FACTOR * EARTH_RADIUS_M * altitude_m))


def min_altitude_for_range(range_m: float) -> float:
    return range_m**2 / (2.0 * K_FACTOR * EARTH_RADIUS_M)


# -------------------------------------------------------------------- sections
def demo_rain():
    """Required RCS at 200 km versus rain rate, per radar class."""
    print("Required target RCS for a 200 km detection (SNR = 13 dB), 10 GHz")
    print(f"rain attenuation: ITU-R P.838, k R^alpha, plus {CLEAR_AIR_DB_PER_KM} dB/km clear air")
    print(f"{'rain [mm/h]':>11s} {'gamma [dB/km]':>13s} " +
          " ".join(f"{name:>20s}" for name in RADARS))
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    curves = {}
    for name, radar in RADARS.items():
        curves[name] = [
            10.0 * np.log10(
                required_rcs_m2(radar, RANGE_M, two_way_attenuation_db(RANGE_M, 5000.0, rate))
            )
            for rate in RAIN_RATES
        ]
    for i, rate in enumerate(RAIN_RATES):
        gamma = rain_attenuation_db_per_km(rate)
        print(f"{rate:11.0f} {gamma:13.3f} " +
              " ".join(f"{curves[name][i]:20.1f}" for name in RADARS))
    for name, values in curves.items():
        radar = RADARS[name]
        ax.plot(RAIN_RATES, values, "o-", label=f"{name} ({radar['tx_power_w']/1e3:g} kW, "
                                               f"{radar['antenna_gain_db']:g} dBi)")
    ax.axhspan(10 * np.log10(RCS_BAND_M2[0]), 10 * np.log10(RCS_BAND_M2[1]),
               color="tab:green", alpha=0.2, label="flying-wing RCS band (target)")
    ax.axhline(10 * np.log10(RCS_TARGET_M2), color="tab:green", ls="--",
               label=f"design target {RCS_TARGET_M2:g} m2")
    ax.set(xlabel="rain rate [mm/h]", ylabel="required RCS at 200 km [dBsm]",
           title="200 km detection threshold vs rain (10 GHz, 5 km target)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)
    _save(fig, "rain_200km.png")


def demo_altitude():
    """RCS margin at 200 km versus altitude, with the radar horizon."""
    print("RCS margin at 200 km (required - target), rain 0 / 5 / 25 mm/h")
    print(f"target RCS = {RCS_TARGET_M2:g} m2; positive margin = below detection")
    print(f"ground-radar horizon at 200 km needs altitude >= {min_altitude_for_range(RANGE_M):.0f} m")
    altitudes = np.linspace(100.0, 15000.0, 300)
    radar = RADARS["X-band fighter AESA"]
    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    for rain_rate in (0.0, 5.0, 25.0):
        margins = [
            10 * np.log10(required_rcs_m2(radar, RANGE_M,
                                         two_way_attenuation_db(RANGE_M, h, rain_rate))
                          / RCS_TARGET_M2)
            for h in altitudes
        ]
        print(f"  rain {rain_rate:g} mm/h: margin {margins[0]:5.1f} dB at 0.1 km, "
              f"{np.interp(5000, altitudes, margins):5.1f} dB at 5 km, "
              f"{margins[-1]:5.1f} dB at 15 km")
        if rain_rate == 0.0:
            ax.plot(altitudes / 1000, margins, "-", label="margin, clear air")
    h_min = min_altitude_for_range(RANGE_M)
    ax.axvspan(0, h_min / 1000, color="tab:gray", alpha=0.2,
               label=f"below horizon (< {h_min/1000:.1f} km)")
    ax.axhline(0, color="k", lw=0.8)
    ax.set(xlabel="target altitude [km]", ylabel="RCS margin [dB]",
           title="Margin at 200 km, X-band fighter AESA (positive = not detected)")
    ax.set_ylim(-5, 60)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)
    _save(fig, "altitude_margin.png")


# --------------------------------------------------------------------- IR model
IR_BANDS_UM = {"MWIR 3-5 um": ir.MWIR_UM, "LWIR 8-12 um": ir.LWIR_UM}
IR_SENSOR = dict(netd_k=0.1, ifov_rad=2e-3, extinction_db_per_km=0.1)


def demo_ir():
    """Exhaust plume mixing, IR band contrast and a point-source detection range."""
    print("IR study: blended exhaust, shielded by the wing (radarlab.ir)")
    print(f"{'x [m]':>7s} {'T [K]':>8s} {'MWIR rel 290 K [dB]':>20s} {'LWIR rel 290 K [dB]':>20s}")
    xs = np.array([0.0, 0.5, 1.0, 2.0, 3.0, 5.0, 10.0])
    bg = ir.band_radiance(290.0, ir.MWIR_UM)
    bl = ir.band_radiance(290.0, ir.LWIR_UM)
    for x in xs:
        t = ir.plume_temperature(x)
        m = 10 * np.log10(ir.band_radiance(t, ir.MWIR_UM) / bg)
        l = 10 * np.log10(ir.band_radiance(t, ir.LWIR_UM) / bl)
        print(f"{x:7.1f} {t:8.0f} {m:20.2f} {l:20.2f}")

    print("\napparent source seen from below: the wing skin, not the nozzle")
    for label, temp in (("wing skin, night", 293.0), ("wing skin, sun-lit", 320.0),
                        ("nozzle, unshielded", 900.0), ("plume at 3 m", ir.plume_temperature(3.0))):
        m = 10 * np.log10(ir.band_radiance(temp, ir.MWIR_UM) / bg)
        print(f"  {label:22s} {temp:6.0f} K  MWIR {m:6.2f} dB vs 290 K")

    print(f"\nIR detection range, point source (NETD {IR_SENSOR['netd_k']*1e3:.0f} mK, "
          f"IFOV {IR_SENSOR['ifov_rad']*1e3:.1f} mrad, {IR_SENSOR['extinction_db_per_km']} dB/km, "
          "night background 260 K)")
    background = 260.0
    for label, temp, area in (
        ("nozzle, unshielded", 900.0, 0.5),
        ("plume at 3 m", ir.plume_temperature(3.0), 2.0),
        ("wing skin, night", 293.0, 5.0),
    ):
        contrast = ir.band_radiance(temp, ir.MWIR_UM) - ir.band_radiance(background, ir.MWIR_UM)
        rng = ir.detection_range_m(contrast, area, background_k=background, **IR_SENSOR)
        print(f"  {label:20s} T {temp:5.0f} K  A {area:4.1f} m2  -> {rng/1000:6.1f} km")

    temps = np.linspace(260.0, 950.0, 300)
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.6))
    x = np.linspace(0.0, 15.0, 300)
    axes[0].plot(x, ir.plume_temperature(x), color="tab:red")
    axes[0].axhline(290, color="k", ls=":", label="ambient 290 K")
    axes[0].set(xlabel="distance behind the nozzle [m]", ylabel="plume temperature [K]",
                title="Exhaust mixing (900 K exit, 3 m mixing length)")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(fontsize=8)

    for band_name, band in IR_BANDS_UM.items():
        ref = ir.band_radiance(290.0, band)
        axes[1].plot(temps, 10 * np.log10([ir.band_radiance(t, band) / ref for t in temps]),
                     label=f"{band_name} vs 290 K")
    axes[1].axhline(0, color="k", lw=0.8)
    axes[1].set(xlabel="source temperature [K]", ylabel="band radiance contrast [dB]",
                title="IR contrast of a grey-body source")
    axes[1].set_xlim(260, 950)
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(fontsize=8)
    _save(fig, "ir_signature.png")

    print("\natmospheric IR transmission at range (extinction, clear night)")
    for extinction_db_per_km in (0.05, 0.2, 1.0):
        print(f"  {extinction_db_per_km:4.2f} dB/km: 10 km {10*extinction_db_per_km:5.1f} dB, "
              f"50 km {50*extinction_db_per_km:6.1f} dB, 200 km {200*extinction_db_per_km:7.1f} dB")


# ------------------------------------------------- real atmosphere, 0.2-20 km
ALTITUDES_M = np.array([0.2, 0.5, 1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 14.0, 18.0, 20.0]) * 1000.0
RANGES_M = np.logspace(2.0, np.log10(200e3), 140)
RHO0 = float(env.standard_atmosphere(0.0).density_kg_m3)
ATMOS_SCALE_HEIGHT_M = 8000.0


def _atm_table():
    print(f"{'h [km]':>7s} {'T [C]':>8s} {'p [hPa]':>10s} {'rho/rho0':>9s}")
    for h in ALTITUDES_M:
        atm = env.standard_atmosphere(h)
        print(f"{h/1000:7.1f} {atm.temperature_C:8.1f} {atm.pressure_Pa/100:10.1f} "
              f"{atm.density_kg_m3/RHO0:9.3f}")


def _path_attenuation_db(range_m, target_alt_m, rain_rate=0.0):
    """Two-way attenuation along a straight ground-to-target path.

    Clear air follows density (8 km scale height); rain fills 0-4 km.
    """
    s = np.linspace(0.0, 1.0, 201)
    z = target_alt_m * s
    rho_mean = float(np.mean(np.exp(-z / ATMOS_SCALE_HEIGHT_M)))
    clear = CLEAR_AIR_DB_PER_KM * (range_m / 1000.0) * rho_mean
    rain_path_km = (range_m / 1000.0) * min(1.0, RAIN_HEIGHT_M / target_alt_m) if target_alt_m > 0 else 0.0
    rain = rain_attenuation_db_per_km(rain_rate) * rain_path_km
    return 2.0 * (clear + rain)


def _detection_range(radar, rcs_m2, target_alt_m, rain_rate=0.0):
    """Largest range where SNR is still at the threshold, inside the horizon."""
    horizon = radar_horizon_m(target_alt_m)
    usable = RANGES_M <= horizon
    snr = np.array([
        snr_db(radar, rcs_m2, r, _path_attenuation_db(r, target_alt_m, rain_rate))
        if ok else -np.inf
        for r, ok in zip(RANGES_M, usable)
    ])
    above = snr >= SNR_MIN_DB
    if not np.any(above):
        return 0.0
    idx = np.where(above)[0][-1]
    if idx == len(RANGES_M) - 1:
        return float(RANGES_M[-1])
    return float(10 ** np.interp(SNR_MIN_DB, [snr[idx + 1], snr[idx]],
                                [np.log10(RANGES_M[idx + 1]), np.log10(RANGES_M[idx])]))


def demo_coverage():
    """Detection map over 100 m .. 200 km and 0.2 .. 20 km altitude."""
    _atm_table()
    radar = RADARS["X-band fighter AESA"]
    rcs_values = {"PO front sector": 10 ** (-4.4 / 10), "design target 0.01 m2": RCS_TARGET_M2}

    print("\nDetection range [km] versus altitude (X-band fighter AESA)")
    print(f"{'h [km]':>7s} " + " ".join(f"{name:>22s}" for name in rcs_values) +
          f" {'(rain 10 mm/h)':>16s}")
    for h in ALTITUDES_M:
        row = " ".join(f"{_detection_range(radar, v, h)/1000:22.1f}" for v in rcs_values.values())
        print(f"{h/1000:7.1f} {row} {_detection_range(radar, RCS_TARGET_M2, h, 10.0)/1000:16.1f}")

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.0), sharey=True)
    for ax, rain_rate in zip(axes, (0.0, 10.0)):
        margin = np.zeros((len(ALTITUDES_M), len(RANGES_M)))
        for i, h in enumerate(ALTITUDES_M):
            att = np.array([_path_attenuation_db(r, h, rain_rate) for r in RANGES_M])
            margin[i] = env.radar_snr_db(
                tx_power_w=radar["tx_power_w"], antenna_gain_db=radar["antenna_gain_db"],
                freq_hz=radar["freq_hz"], rcs_m2=10 ** (-4.4 / 10), range_m=RANGES_M,
                bandwidth_hz=radar["bandwidth_hz"], noise_figure_db=radar["noise_figure_db"],
                system_losses_db=radar["system_losses_db"], attenuation_db=att,
            ) - SNR_MIN_DB
        mesh = ax.pcolormesh(RANGES_M / 1000, ALTITUDES_M / 1000, margin,
                             cmap="RdYlGn_r", vmin=-60, vmax=60, shading="auto")
        ax.contour(RANGES_M / 1000, ALTITUDES_M / 1000, margin, levels=[0], colors="k", linewidths=1.2)
        horizons = np.array([radar_horizon_m(h) for h in ALTITUDES_M]) / 1000
        ax.plot(horizons, ALTITUDES_M / 1000, "k--", lw=1.0, label="radio horizon")
        ax.fill_betweenx(ALTITUDES_M / 1000, horizons, RANGES_M[-1] / 1000,
                         color="0.85", alpha=0.6)
        ax.set(xscale="log", xlabel="range [km]", ylabel="target altitude [km]",
               title=f"SNR margin, PO front RCS, rain {rain_rate:g} mm/h")
        ax.legend(loc="lower right", fontsize=7)
        fig.colorbar(mesh, ax=ax, label="margin [dB] (> 0 = detected)")
    fig.tight_layout()
    _save(fig, "coverage_map.png")


def demo_ir_altitude():
    """IR detection range versus altitude with the ISA profile."""
    sensor = dict(netd_k=0.1, ifov_rad=2e-3)
    background_k = 250.0
    alphas = np.linspace(0.0, 1.0, 200)

    def ir_extinction(path_m, target_alt_m):
        z = target_alt_m * alphas
        molecular = np.mean(np.exp(-z / ATMOS_SCALE_HEIGHT_M))
        aerosol = np.mean(np.exp(-z / 2000.0))
        return 0.05 * molecular + 0.05 * aerosol

    def ir_detection_range(contrast, area, target_alt_m):
        best = 0.0
        for r in np.logspace(1, np.log10(200e3), 120):
            alpha_db_km = ir_extinction(r, target_alt_m)
            tau = 10 ** (-alpha_db_km * r / 1000 / 10)
            nei = sensor["netd_k"] * sensor["ifov_rad"] ** 2 * ir.d_band_radiance_dt(background_k, ir.MWIR_UM)
            if contrast * area * tau / (r**2 * nei) < 5.0:
                break
            best = r
        return best

    print("\nIR detection range [km] versus altitude (MWIR, night sky 250 K)")
    print(f"{'h [km]':>7s} {'T [C]':>8s} {'nozzle 900 K':>14s} {'plume 3 m':>12s} {'shielded wing':>15s}")
    for h in ALTITUDES_M:
        temp_c = env.standard_atmosphere(h).temperature_C
        plume_t = float(ir.plume_temperature(3.0))
        nozzle = ir_detection_range(
            ir.band_radiance(900.0, ir.MWIR_UM) - ir.band_radiance(background_k, ir.MWIR_UM), 0.5, h)
        plume = ir_detection_range(
            ir.band_radiance(plume_t, ir.MWIR_UM) - ir.band_radiance(background_k, ir.MWIR_UM), 2.0, h)
        shielded = ir_detection_range(
            ir.band_radiance(293.0, ir.MWIR_UM) - ir.band_radiance(background_k, ir.MWIR_UM), 5.0, h)
        print(f"{h/1000:7.1f} {temp_c:8.1f} {nozzle/1000:14.1f} {plume/1000:12.1f} {shielded/1000:15.1f}")

    fig, ax = plt.subplots(figsize=(8.0, 4.8))
    for label, temp, area, style in (
        ("nozzle 900 K, 0.5 m2", 900.0, 0.5, "-"),
        ("plume at 3 m, 2 m2", float(ir.plume_temperature(3.0)), 2.0, "--"),
        ("shielded: wing skin 293 K, 5 m2", 293.0, 5.0, ":"),
    ):
        contrast = ir.band_radiance(temp, ir.MWIR_UM) - ir.band_radiance(background_k, ir.MWIR_UM)
        ranges = [ir_detection_range(contrast, area, h) / 1000 for h in ALTITUDES_M]
        ax.plot(ALTITUDES_M / 1000, ranges, style, marker="o", ms=3, label=label)
    ax.set(xlabel="target altitude [km]", ylabel="IR detection range [km]",
           title="MWIR detection range vs altitude (ISA, night sky 250 K)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)
    _save(fig, "ir_altitude.png")


SECTIONS = {
    "rain": demo_rain,
    "altitude": demo_altitude,
    "coverage": demo_coverage,
    "ir": demo_ir,
    "ir_altitude": demo_ir_altitude,
}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one part of the flying-wing survival study (or all).",
    )
    parser.add_argument("section", nargs="?", default="all",
                        choices=[*SECTIONS, "all"],
                        help="which part to run (default: all)")
    args = parser.parse_args(argv)
    names = list(SECTIONS) if args.section == "all" else [args.section]
    for name in names:
        print(f"\n=== {name} ===")
        SECTIONS[name]()


if __name__ == "__main__":
    main()
