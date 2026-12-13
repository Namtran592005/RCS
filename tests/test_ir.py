import numpy as np
import pytest

from radarlab import ir


def _trapezoid(values, x):
    return np.sum(0.5 * (values[1:] + values[:-1]) * np.diff(x))


def test_planck_reaches_rayleigh_jeans():
    lam, temp = 1e-2, 300.0
    expected = 2 * ir.PLANCK_C * ir.BOLTZMANN * temp / lam**4
    assert ir.planck_spectral_radiance(lam, temp) == pytest.approx(expected, rel=5e-3)


def test_planck_integrates_to_stefan_boltzmann():
    temp = 500.0
    lam = np.linspace(0.5e-6, 120e-6, 120_000)
    total = _trapezoid(ir.planck_spectral_radiance(lam, temp), lam) * np.pi
    assert total == pytest.approx(ir.STEFAN_BOLTZMANN * temp**4, rel=2e-2)


def test_band_radiance_grows_with_temperature():
    values = [ir.band_radiance(t, ir.MWIR_UM) for t in (250, 300, 400, 600, 900)]
    assert np.all(np.diff(values) > 0)
    assert ir.band_radiance(900, ir.MWIR_UM) > ir.band_radiance(300, ir.MWIR_UM)


def test_plume_temperature_limits():
    assert ir.plume_temperature(0.0) == pytest.approx(900.0)
    assert ir.plume_temperature(1e6) == pytest.approx(290.0)
    assert np.all(np.diff(ir.plume_temperature(np.linspace(0, 20, 50))) < 0)


def test_transmission_decays_with_range():
    assert ir.atmospheric_transmission_db(0.0, 0.2) == 0.0
    assert ir.atmospheric_transmission_db(10_000.0, 0.2) == pytest.approx(-2.0)


def test_detection_range_scales_with_source():
    kwargs = dict(netd_k=5.0, ifov_rad=5e-3, extinction_db_per_km=0.1)
    r1 = ir.detection_range_m(ir.band_radiance(600, ir.MWIR_UM), 1.0, **kwargs)
    r4 = ir.detection_range_m(ir.band_radiance(600, ir.MWIR_UM), 4.0, **kwargs)
    assert r4 > 1.8 * r1  # sqrt(4) with a little extinction
    r_more_extinction = ir.detection_range_m(
        ir.band_radiance(600, ir.MWIR_UM), 1.0, netd_k=5.0, ifov_rad=5e-3,
        extinction_db_per_km=2.0,
    )
    assert r_more_extinction < r1


def test_detection_range_is_zero_without_contrast():
    assert ir.detection_range_m(0.0, 1.0, netd_k=0.05, ifov_rad=5e-4) == 0.0
