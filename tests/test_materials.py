import numpy as np
import pytest

from radarlab import materials as mat


def test_copper_skin_depth_known_value():
    # delta = sqrt(2 / (omega*mu0*sigma)); at 1 GHz and 5.8e7 S/m this is 2.09 um.
    cu = mat.get("copper")
    assert cu.skin_depth(1e9) == pytest.approx(2.09e-6, rel=0.01)


def test_air_is_unity():
    air = mat.get("air")
    assert air.eps_r(10e9) == pytest.approx(1.0)
    assert air.mu_r(10e9) == pytest.approx(1.0)


def test_debye_limits():
    foam = mat.get("carbon_foam")
    low = foam.eps_r(1e3).real
    high = foam.eps_r(1e15).real
    assert low == pytest.approx(foam.eps_inf + foam.debye_eps[0].delta, rel=1e-3)
    assert high == pytest.approx(foam.eps_inf, rel=1e-3)


def test_metal_temperature_dependence():
    cu = mat.get("copper")
    assert cu.conductivity(100) < cu.conductivity(20)
    assert cu.skin_depth(10e9, 100) > cu.skin_depth(10e9, 20)


def test_array_inputs_broadcast():
    cu = mat.get("copper")
    freqs = np.array([1e9, 5e9, 10e9])
    temps = np.array([0.0, 20.0, 100.0])
    delta = cu.skin_depth(freqs, temps)
    assert delta.shape == (3,)
    assert np.all(np.diff(delta) < 0)  # higher frequency -> thinner skin


def test_unknown_material_message():
    with pytest.raises(KeyError, match="available"):
        mat.get("unobtainium")
