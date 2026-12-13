import numpy as np
import pytest

from radarlab import rcs2d
from radarlab.fdtd import FDTD2D
from radarlab.materials import C0

F0 = 10e9
LAM = C0 / F0
DX = LAM / 20


def test_tfsf_incident_field_matches_1d():
    g = FDTD2D(120, 120, DX, npml=10)
    g.setup_plane_wave()
    g.run(120, F0, (60 * DX, 60 * DX), 8 * DX, n_probe=32)
    i0, i1, j0, j1 = g.tfsf
    mid = (j0 + j1) // 2
    diff = np.max(np.abs(g.ez[i0 + 4:i1 - 4, mid] - g.inc.ez[i0 + 4:i1 - 4]))
    assert diff < 1e-5 * np.max(np.abs(g.inc.ez))


def test_empty_domain_has_no_scattering():
    g = FDTD2D(120, 120, DX, npml=10)
    g.setup_plane_wave()
    res = g.run(250, F0, (60 * DX, 60 * DX), 8 * DX, n_probe=64)
    assert 10 * np.log10(res.scattering_width_m.max() / LAM) < -45


def test_cylinder_matches_exact_series():
    nx = 160
    g = FDTD2D(nx, nx, DX, npml=10)
    g.setup_plane_wave()
    a = 0.5 * LAM
    c = (nx // 2) * DX
    g.add_circle(c, c, a, pec=True)
    res = g.run(700, F0, (c, c), 0.8 * LAM, n_probe=120)
    exact = rcs2d.pec_cylinder_scattering_width(a, F0, res.angles_rad)
    fd_db = 10 * np.log10(np.maximum(res.scattering_width_m, 1e-30))
    ex_db = 10 * np.log10(np.maximum(exact, 1e-30))
    assert np.median(np.abs(fd_db - ex_db)) < 1.5


def test_pec_mask_area():
    nx = 120
    g = FDTD2D(nx, nx, DX, npml=10)
    a = 5 * DX
    c = (nx // 2) * DX
    g.add_circle(c, c, a, pec=True)
    expected = np.pi * a**2 / DX**2
    assert g.pec.sum() == pytest.approx(expected, rel=0.15)
