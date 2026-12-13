import numpy as np
import pytest

from radarlab import environment as env


def test_isa_sea_level():
    atm = env.standard_atmosphere(0.0)
    assert atm.temperature_K == pytest.approx(288.15)
    assert atm.pressure_Pa == pytest.approx(101325.0)
    assert atm.density_kg_m3 == pytest.approx(1.225, rel=1e-3)


def test_isa_tropopause():
    atm = env.standard_atmosphere(11000.0)
    assert atm.temperature_K == pytest.approx(216.65, rel=1e-3)
    assert atm.pressure_Pa == pytest.approx(22632.0, rel=1e-3)


def test_refractivity_typical_and_humid():
    n50 = env.refractivity_n_units(20, 1013.25, 50)
    assert n50 == pytest.approx(318.8, abs=0.5)
    assert env.refractivity_n_units(20, 1013.25, 90) > n50


def test_refractive_index():
    n = env.refractive_index(20, 1013.25, 50)
    assert 1.0002 < n < 1.0004


def test_duct_detection_on_synthetic_profile():
    h = np.linspace(0, 500, 501)
    M = 300 + 0.13 * h
    M[(h >= 100) & (h <= 200)] -= 0.5 * (h[(h >= 100) & (h <= 200)] - 100)
    ducts = env.find_ducts(h, M, min_thickness_m=20)
    assert len(ducts) == 1
    assert ducts[0]["start_m"] == pytest.approx(100, abs=2)
    assert ducts[0]["end_m"] == pytest.approx(200, abs=2)


def test_radar_range_is_consistent():
    kwargs = dict(tx_power_w=10e3, antenna_gain_db=30, freq_hz=10e9, rcs_m2=1.0,
                  bandwidth_hz=1e6, noise_figure_db=3.0, system_losses_db=3.0)
    r = env.max_detect_range_m(snr_min_db=13, **kwargs)
    snr = env.radar_snr_db(range_m=r, **kwargs)
    assert snr == pytest.approx(13.0, abs=1e-6)


def test_doppler_shift():
    # 100 m/s closing target at 10 GHz -> 2*v*f/c ~ 6.67 kHz
    assert env.doppler_hz(100.0, 10e9) == pytest.approx(2 * 100 * 10e9 / env.C0)
