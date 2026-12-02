"""Small A/B testing toolkit. Unit of analysis = unit of randomization (one row per user)."""
from dataclasses import dataclass

import numpy as np
from scipy import optimize, stats


@dataclass
class Result:
    diff: float  # B minus A
    ci_low: float
    ci_high: float
    p_value: float


def _check_rate(p):
    if not 0 < p < 1:
        raise ValueError(f"rate must be between 0 and 1, got {p}")


def sample_size(p_base, mde_abs, alpha=0.05, power=0.8):
    """Users per arm to detect an absolute lift `mde_abs` (two-sided, same formula as R power.prop.test)."""
    p1, p2 = p_base, p_base + mde_abs
    _check_rate(p1)
    _check_rate(p2)
    if mde_abs == 0:
        raise ValueError("mde_abs must be non-zero")
    pbar = (p1 + p2) / 2
    za, zb = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    root = za * np.sqrt(2 * pbar * (1 - pbar)) + zb * np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))
    return int(np.ceil(root**2 / mde_abs**2))


def power(p_base, lift_abs, n_per_arm, alpha=0.05):
    p1, p2 = p_base, p_base + lift_abs
    _check_rate(p1)
    _check_rate(p2)
    pbar = (p1 + p2) / 2
    za = stats.norm.ppf(1 - alpha / 2)
    z = abs(lift_abs) * np.sqrt(n_per_arm) - za * np.sqrt(2 * pbar * (1 - pbar))
    return float(stats.norm.cdf(z / np.sqrt(p1 * (1 - p1) + p2 * (1 - p2))))


def mde(p_base, n_per_arm, alpha=0.05, target_power=0.8):
    """Smallest absolute uplift detectable with n_per_arm users."""
    _check_rate(p_base)
    hi = 1 - p_base - 1e-9
    return float(optimize.brentq(lambda d: power(p_base, d, n_per_arm, alpha) - target_power, 1e-9, hi))


def ztest_proportions(x_a, n_a, x_b, n_b, alpha=0.05):
    """Two-proportion z-test: pooled SE for the p-value, unpooled SE for the CI."""
    pa, pb = x_a / n_a, x_b / n_b
    pool = (x_a + x_b) / (n_a + n_b)
    se0 = np.sqrt(pool * (1 - pool) * (1 / n_a + 1 / n_b))
    se1 = np.sqrt(pa * (1 - pa) / n_a + pb * (1 - pb) / n_b)
    return _result(pb - pa, se1, alpha, p_se=se0)


def _result(diff, se, alpha, p_se=None):
    p_se = se if p_se is None else p_se
    z = stats.norm.ppf(1 - alpha / 2)
    p = 2 * stats.norm.sf(abs(diff) / p_se) if p_se > 0 else 1.0
    return Result(float(diff), float(diff - z * se), float(diff + z * se), float(p))


def ttest_means(a, b, alpha=0.05):
    """Large-sample difference in means (unequal variances)."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return _result(b.mean() - a.mean(), np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)), alpha)


def bootstrap_diff(a, b, n_boot=2000, alpha=0.05, seed=0):
    """Percentile bootstrap CI for mean(b) - mean(a)."""
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = [rng.choice(b, len(b)).mean() - rng.choice(a, len(a)).mean() for _ in range(n_boot)]
    lo, hi = np.quantile(d, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def _ratio(num, den):
    """Ratio of means and its delta-method variance."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    r = num.mean() / den.mean()
    return r, np.var(num - r * den, ddof=1) / len(num) / den.mean() ** 2


def ratio_test(num_a, den_a, num_b, den_b, alpha=0.05):
    """Difference in ratio metrics (e.g. revenue / orders) with one row per user."""
    ra, va = _ratio(num_a, den_a)
    rb, vb = _ratio(num_b, den_b)
    return _result(rb - ra, np.sqrt(va + vb), alpha)


def cuped(y, x):
    """Return (adjusted y, variance reduction). x: one or more PRE-exposure covariates.

    Fit on both arms pooled, so call it once before splitting into A and B.
    """
    y = np.asarray(y, float)
    x = np.asarray(x, float).reshape(len(y), -1)
    xc = x - x.mean(axis=0)
    theta, *_ = np.linalg.lstsq(xc, y - y.mean(), rcond=None)
    adj = y - xc @ theta
    return adj, float(1 - adj.var() / y.var())


def srm_check(n_a, n_b, expected_a=0.5, alpha=0.001):
    """Chi-square sample ratio mismatch. Returns (p_value, ok). Strict alpha: an SRM voids the test."""
    n = n_a + n_b
    p = stats.chisquare([n_a, n_b], [n * expected_a, n * (1 - expected_a)]).pvalue
    return float(p), bool(p >= alpha)


def guardrail(result, baseline, max_drop):
    """Non-inferiority for a higher-is-better metric: pass only if the CI rules out a
    relative drop bigger than max_drop. An inconclusive result fails."""
    if baseline <= 0:
        raise ValueError("baseline must be positive")
    return bool(result.ci_low / baseline > -max_drop)
