import numpy as np
import pytest

from radarlab import absorber as ab
from radarlab.materials import ETA0, get


def test_salisbury_screen_matches_at_design_frequency():
    f0 = 10e9
    stack = ab.design_salisbury(f0)
    rl = ab.reflection_loss_db(np.array([f0]), stack)[0]
    assert rl > 60


def test_lossless_dielectric_on_pec_reflects_everything():
    stack = [ab.DielectricLayer(get("ptfe"), 0.003)]
    gamma = ab.reflectivity(np.linspace(8e9, 12e9, 11), stack)
    assert np.allclose(np.abs(gamma), 1.0, atol=1e-3)


def test_normal_incidence_polarisations_agree():
    stack = ab.design_salisbury(10e9)
    f = np.array([9e9, 10e9, 11e9])
    assert np.allclose(
        ab.reflectivity(f, stack, pol="TE"),
        ab.reflectivity(f, stack, pol="TM"),
    )


def test_single_resistive_sheet_on_pec():
    # A sheet in direct contact with the metal is shorted: Gamma = -1.
    gamma = complex(ab.reflectivity(np.array([10e9]), [ab.ResistiveSheet(1.5 * ETA0)])[0])
    assert gamma == pytest.approx(-1.0)


def test_conductive_sheet_reflects_instead_of_absorbing():
    # Copper tape (~0.02 ohm/sq) is a conductor, not a radar absorber: as the
    # outer layer it reflects (|Gamma| -> 1) instead of absorbing.
    stack = [ab.ResistiveSheet(0.02), ab.DielectricLayer(get("air"), 5e-3)]
    gamma = ab.reflectivity(np.array([10e9]), stack)
    assert np.abs(gamma[0]) > 0.99


def test_resistive_sheet_over_free_space():
    rs = 1.5 * ETA0
    gamma = complex(ab.reflectivity(np.array([10e9]), [ab.ResistiveSheet(rs)], backing="free_space")[0])
    z_in = rs * ETA0 / (rs + ETA0)
    assert gamma == pytest.approx((z_in - ETA0) / (z_in + ETA0))


def test_absorbance_bounds():
    stack = ab.design_salisbury(10e9)
    f = np.linspace(5e9, 15e9, 21)
    a = ab.absorbance(f, stack)
    assert np.all(a >= -1e-9) and np.all(a <= 1 + 1e-9)


def test_optimiser_does_not_get_worse():
    template = [
        ab.ResistiveSheet(377.0),
        ab.DielectricLayer(get("air"), 5e-3),
        ab.ResistiveSheet(377.0),
        ab.DielectricLayer(get("air"), 5e-3),
    ]
    band = np.linspace(8e9, 12e9, 9)
    best, score = ab.optimize_thicknesses(band, [0.0], template, maxiter=15, popsize=6, seed=1)
    start = np.mean(np.abs(ab.reflectivity(band, template)) ** 2)
    assert score <= start + 1e-6
    assert len(best) == len(template)
