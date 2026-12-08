import math
import numpy as np
import pytest
from pipeguard import integrity as I, probabilistic as MC


@pytest.mark.parametrize("method", MC.METHODS)
def test_vectorised_matches_deterministic(method):
    rng = np.random.default_rng(1)
    d = rng.uniform(0, 7, 50)
    L = rng.uniform(10, 1500, 50)
    smys, smts = 360.0, 460.0
    vec = MC.pf_vectorised(method, 508, 9.5, d, L, smys, smts)
    ref = [I.failure_pressure(method, 508, 9.5, di, Li, smys, smts) for di, Li in zip(d, L)]
    assert np.allclose(vec, ref, rtol=1e-12)


def test_sd_from_tolerance():
    # ±10 % at 80 % confidence -> z = 1.2816
    assert MC.sd_from_tolerance(1.0, 0.80) == pytest.approx(1 / 1.28155, rel=1e-4)
    with pytest.raises(ValueError):
        MC.sd_from_tolerance(1.0, 1.0)


def _det_inputs(**kw):
    base = dict(t_cov=0, d0_sd=0, L0_sd=0, sy_cov=0, su_cov=0, rate_cov=0, p_cov=0,
                model_cov=0, sy_bias=1.0, su_bias=1.0, n=200)
    base.update(kw)
    return MC.MCInputs(**base)


def test_zero_variance_collapses_to_deterministic_burst_time():
    # With all scatter removed every sample fails at the same time, which must
    # equal the deterministic time at which Pf (actual strength, SF = 1) = P.
    inp = _det_inputs(L0=400.0, rate_mean=0.2, p_mean=7.0)
    res = MC.run_monte_carlo(inp)
    tf = np.minimum(res.t_burst, res.t_leak)
    assert np.ptp(tf) == pytest.approx(0, abs=1e-9)
    rl = I.remaining_life("B31G modified", 508, 9.5, 3.0, 400.0, 360, 460, 7.0, 0.2,
                          safety_factor=1.0, horizon_y=50)
    assert tf[0] == pytest.approx(rl.years, rel=1e-6)
    # step-function PoF
    assert res.time_to_target(0.5) == pytest.approx(rl.years, abs=0.3)


def test_zero_variance_leak_time():
    # short defect at low pressure: leak governs, T = (0.8 t - d0)/r = (7.6-3)/0.2 = 23 y
    inp = _det_inputs(L0=20.0, rate_mean=0.2, p_mean=2.0)
    res = MC.run_monte_carlo(inp)
    assert np.allclose(res.t_leak, 23.0)
    assert np.isinf(res.t_burst).all()
    assert res.burst_share() == 0.0


def test_pof_curves_monotone_and_bounded():
    res = MC.run_monte_carlo(MC.MCInputs(n=5000))
    for c in (res.pof_total, res.pof_burst, res.pof_leak):
        assert np.all(np.diff(c) >= 0) and c.min() >= 0 and c.max() <= 1
    assert np.all(res.pof_total >= np.maximum(res.pof_burst, res.pof_leak) - 1e-12)


def test_reproducible_with_seed_and_converges():
    a = MC.run_monte_carlo(MC.MCInputs(n=5000, seed=7))
    b = MC.run_monte_carlo(MC.MCInputs(n=5000, seed=7))
    assert np.array_equal(a.pof_total, b.pof_total)
    # two independent large runs agree within 4 standard errors at 20 years
    c = MC.run_monte_carlo(MC.MCInputs(n=40000, seed=1))
    d = MC.run_monte_carlo(MC.MCInputs(n=40000, seed=2))
    i = np.searchsorted(c.years, 20.0)
    se = math.sqrt(c.pof_total[i] * (1 - c.pof_total[i]) / 40000)
    assert abs(c.pof_total[i] - d.pof_total[i]) < 4 * math.sqrt(2) * se


def test_more_uncertainty_means_earlier_low_pof():
    lo = MC.run_monte_carlo(MC.MCInputs(rate_cov=0.1, n=20000))
    hi = MC.run_monte_carlo(MC.MCInputs(rate_cov=0.8, n=20000))
    assert hi.time_to_target(1e-3) < lo.time_to_target(1e-3)


def test_growth_rate_dominates_sensitivity():
    res = MC.run_monte_carlo(MC.MCInputs(n=10000))
    assert res.sensitivity.index[0] == "Growth rate"
    assert res.sensitivity["Growth rate"] < 0


def test_beta_matches_pof():
    res = MC.run_monte_carlo(MC.MCInputs(n=5000))
    b = res.beta()
    i = np.flatnonzero((res.pof_total > 0) & (res.pof_total < 1))[0]
    from statistics import NormalDist
    assert NormalDist().cdf(-b[i]) == pytest.approx(res.pof_total[i])


def test_already_failed_defect():
    res = MC.run_monte_carlo(_det_inputs(d0=8.0, L0=400.0, p_mean=7.0))
    assert res.pof_now == 1.0 and res.time_to_target(1e-3) == 0.0


@pytest.mark.parametrize("bad", [dict(d0=9.5), dict(n=10), dict(method="RSTRENG"),
                                 dict(rate_cov=-0.1), dict(p_mean=0.0)])
def test_invalid_inputs(bad):
    with pytest.raises(ValueError):
        MC.run_monte_carlo(MC.MCInputs(**bad))
