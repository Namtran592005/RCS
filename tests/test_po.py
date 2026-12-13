import numpy as np
import pytest

from radarlab import po

C0 = po.C0
FREQ = 10e9
LAM = C0 / FREQ


def plate(size=1.0):
    sq = np.array([[0, 0, 0], [size, 0, 0], [size, size, 0], [0, size, 0]], float)
    return np.array([sq[[0, 1, 2]], sq[[0, 2, 3]]])


def uv_sphere(radius, n_lat, n_lon):
    tris = []
    for i in range(n_lat):
        t0, t1 = np.pi * i / n_lat, np.pi * (i + 1) / n_lat
        for j in range(n_lon):
            p0, p1 = 2 * np.pi * j / n_lon, 2 * np.pi * (j + 1) / n_lon

            def pt(t, p):
                return radius * np.array([np.sin(t) * np.cos(p), np.sin(t) * np.sin(p), np.cos(t)])

            a, b, c, d = pt(t0, p0), pt(t0, p1), pt(t1, p1), pt(t1, p0)
            tris += [[a, b, c], [a, c, d]]
    return np.array(tris)


def test_plate_normal_incidence_matches_po_formula():
    sigma = po.po_monostatic_rcs(plate(), FREQ, [[0, 0, -1]])[0]
    assert sigma == pytest.approx(4 * np.pi / LAM**2, rel=1e-6)


def test_plate_oblique_matches_analytic_integral():
    theta = np.deg2rad(20)
    k_i = np.array([np.sin(theta), 0, -np.cos(theta)])
    sigma = po.po_monostatic_rcs(plate(), FREQ, [k_i])[0]
    u = 2 * np.pi * np.sin(theta) / LAM
    expected = 4 * np.pi / LAM**2 * np.cos(theta) ** 2 * (np.sin(u) / u) ** 2
    assert sigma == pytest.approx(expected, rel=2e-2)


def test_polarisation_pair_agrees_for_plate():
    h = po.po_monostatic_rcs(plate(), FREQ, [[0.2, 0, -1]], polarization="h")[0]
    v = po.po_monostatic_rcs(plate(), FREQ, [[0.2, 0, -1]], polarization="v")[0]
    assert h == pytest.approx(v, rel=1e-6)


def test_stl_round_trip(tmp_path):
    tris = plate()
    path = tmp_path / "plate.stl"
    po.write_stl(path, tris)
    back = po.read_stl(path)
    assert back.shape == tris.shape
    assert np.allclose(back, tris, atol=1e-6)


def test_sphere_approaches_optical_limit():
    # coarse tessellation converges slowly: 40k triangles lands within 20 % of pi a^2
    sigma = po.po_monostatic_rcs(uv_sphere(1.0, 100, 200), FREQ, [[-1.0, 0, 0]])[0]
    assert sigma == pytest.approx(np.pi, rel=0.2)


def test_aspect_directions_point_at_the_target():
    d = po.aspect_directions(0)
    assert np.allclose(d, [[-1.0, 0, 0]])
    d = po.aspect_directions(90)
    assert np.allclose(d, [[0.0, -1.0, 0]])
