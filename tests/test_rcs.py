import numpy as np
import pytest

from radarlab import rcs2d, rcs3d
from radarlab.materials import C0

FREQ = 10e9
LAM = C0 / FREQ


def test_dielectric_cylinder_eps_one_is_invisible():
    angles = np.linspace(-np.pi, np.pi, 91)
    w = rcs2d.dielectric_cylinder_scattering_width(0.015, FREQ, 1.0, angles)
    assert np.max(w) < 1e-20


def test_cylinder_pattern_is_symmetric():
    angles = np.linspace(-np.pi, np.pi, 181)
    w = rcs2d.pec_cylinder_scattering_width(0.015, FREQ, angles)
    assert np.allclose(w, w[::-1], rtol=1e-9)


def test_high_index_dielectric_approaches_pec():
    angles = np.linspace(-np.pi, np.pi, 181)
    pec = rcs2d.pec_cylinder_scattering_width(0.015, FREQ, angles)
    diel = rcs2d.dielectric_cylinder_scattering_width(0.015, FREQ, 40.0, angles)
    # At ka = 3.14 the convergence to the PEC limit is within a couple of dB.
    assert np.median(np.abs(10 * np.log10(diel) - 10 * np.log10(pec))) < 2.0


def test_dielectric_cylinder_guard():
    with pytest.raises(ValueError, match="PEC model"):
        rcs2d.dielectric_cylinder_scattering_width(0.015, FREQ, 1e8 - 1e8j, np.array([0.0]))


def test_sphere_rayleigh_limit():
    x = 0.01
    a = 1.0
    f = x * C0 / (2 * np.pi * a)
    sigma = rcs3d.pec_sphere_rcs(a, f)
    assert sigma / (np.pi * a**2) == pytest.approx(9 * x**4, rel=1e-3)


def test_sphere_optical_limit():
    x = 20.0
    a = 1.0
    f = x * C0 / (2 * np.pi * a)
    sigma = rcs3d.pec_sphere_rcs(a, f)
    assert sigma / (np.pi * a**2) == pytest.approx(1.0, rel=0.10)


def test_plate_normal_incidence_formula():
    a = b = 0.3
    sigma = rcs3d.flat_plate_rcs(a, b, FREQ)
    assert sigma == pytest.approx(4 * np.pi * (a * b) ** 2 / LAM**2)


def test_plate_aspect_rolloff():
    broadside = rcs3d.flat_plate_rcs(0.3, 0.3, FREQ, 0)
    tilted = rcs3d.flat_plate_rcs(0.3, 0.3, FREQ, 10)
    assert tilted < broadside


def test_plate_po_null():
    # physical optics has a null where u = 2*pi*a*sin(theta)/lambda = pi
    a = 0.3
    theta = np.degrees(np.arcsin(LAM / (2 * a)))
    assert rcs3d.flat_plate_rcs(a, a, FREQ, theta) == pytest.approx(0.0, abs=1e-3)


def test_rcs_db():
    assert rcs3d.rcs_db(1.0) == pytest.approx(0.0)
    assert rcs3d.rcs_db(0.1) == pytest.approx(-10.0)
