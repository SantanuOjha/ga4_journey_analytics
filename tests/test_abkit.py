import numpy as np
import pytest

import abkit


def test_sample_size_matches_known_value():
    # R: power.prop.test(p1 = .10, p2 = .12, power = .80) -> n = 3840.85
    assert abkit.sample_size(0.10, 0.02) == 3841


def test_power_and_mde_invert_sample_size():
    n = abkit.sample_size(0.10, 0.02)
    assert abkit.power(0.10, 0.02, n) == pytest.approx(0.80, abs=1e-3)
    assert abkit.mde(0.10, n) == pytest.approx(0.02, abs=1e-4)


def test_invalid_rates_rejected():
    with pytest.raises(ValueError):
        abkit.sample_size(0.99, 0.02)
    with pytest.raises(ValueError):
        abkit.sample_size(0.5, 0)


def test_ztest_hand_computed():
    # pooled p = .11, se = sqrt(.11 * .89 * .002) = .013993, z = 1.42929, p = .1529
    r = abkit.ztest_proportions(100, 1000, 120, 1000)
    assert r.diff == pytest.approx(0.02)
    assert r.p_value == pytest.approx(0.1529, abs=2e-4)
    assert r.ci_low < 0 < r.ci_high


def test_bootstrap_agrees_with_analytic_ci():
    rng = np.random.default_rng(1)
    a, b = rng.binomial(1, 0.4, 4000), rng.binomial(1, 0.45, 4000)
    z = abkit.ztest_proportions(a.sum(), 4000, b.sum(), 4000)
    assert abkit.bootstrap_diff(a, b) == pytest.approx((z.ci_low, z.ci_high), abs=0.003)


def test_ratio_delta_method_controls_false_positives():
    # sessions per user vary and correlate with the numerator: naive per-session tests fail here
    rng = np.random.default_rng(2)
    hits = 0
    for _ in range(1000):
        den = 1 + rng.poisson(2, 1000)
        num = rng.binomial(den, rng.beta(2, 5, 1000))
        hits += abkit.ratio_test(num[:500], den[:500], num[500:], den[500:]).p_value < 0.05
    assert 0.03 < hits / 1000 < 0.07


def test_cuped_reduces_variance_by_r_squared_and_keeps_mean():
    rng = np.random.default_rng(3)
    x = rng.normal(size=50_000)
    y = 5 + 0.6 * x + 0.8 * rng.normal(size=50_000)  # corr = 0.6, so reduction = 0.36
    adj, reduction = abkit.cuped(y, x)
    assert reduction == pytest.approx(0.36, abs=0.01)
    assert adj.mean() == pytest.approx(y.mean())


def test_srm():
    p, ok = abkit.srm_check(5000, 5000)
    assert p == 1 and ok
    # chi2 = 2 * 50^2 / 500 = 10, 1 df, p = .00157
    assert abkit.srm_check(550, 450)[0] == pytest.approx(0.00157, abs=1e-5)
    assert not abkit.srm_check(5300, 4700)[1]


def test_guardrail_requires_ci_to_rule_out_harm():
    ok = abkit.Result(diff=0.0, ci_low=-1.0, ci_high=1.0, p_value=1.0)
    wide = abkit.Result(diff=0.0, ci_low=-10.0, ci_high=10.0, p_value=1.0)
    assert abkit.guardrail(ok, baseline=100, max_drop=0.05)
    assert not abkit.guardrail(wide, baseline=100, max_drop=0.05)
