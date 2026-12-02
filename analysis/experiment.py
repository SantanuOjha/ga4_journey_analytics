"""Simulated A/B test on real checkout users: inject a known lift and see if abkit recovers it.

Unit: user, at their first session with begin_checkout, 2020-11-01 to the end of the clean window.
(begin_checkout and purchase are tracked in November; only add_to_cart is not.)
Metric: order in that session. Covariates use sessions BEFORE it, so treatment cannot affect them.
The treatment is SIMULATED: randomization is ours and the lift is injected, not observed.
"""
import sys

import numpy as np
import pandas as pd

from common import CLEAN_END, ROOT, load_sessions, save_json

sys.path.insert(0, str(ROOT))
import abkit  # noqa: E402

SEED, N_SIMS = 42, 2000
PRE = ["sessions", "orders", "engagement_sec", "page_views", "did_view_item", "did_add_to_cart"]

s = load_sessions()
s = s[s.session_date <= CLEAN_END]
t = (s[s.did_begin_checkout].sort_values(["begin_checkout_ts_us", "session_key"])
     .drop_duplicates("user_pseudo_id").set_index("user_pseudo_id"))
prior = s.join(t.session_start_ts_us.rename("trigger_ts"), on="user_pseudo_id", how="inner")
prior = prior[prior.session_start_ts_us < prior.trigger_ts].assign(sessions=1)
pre = prior.groupby("user_pseudo_id")[PRE].sum().astype(float).reindex(t.index, fill_value=0.0)
X = np.log1p(pre.to_numpy())
y0 = t.did_purchase.to_numpy(int)
rev0, ord0 = t.revenue_usd.to_numpy(float), t.orders.to_numpy(float)
base, n = y0.mean(), len(t)
buyers = np.flatnonzero(y0)


def simulate(rng, lift):
    """50/50 split; in B, flip non-buyers to buyers so expected conversion rises by `lift`."""
    b = rng.random(n) < 0.5
    flip = b & (y0 == 0) & (rng.random(n) < lift / (1 - base))
    y, rev, orders = y0.copy(), rev0.copy(), ord0.copy()
    donors = rng.choice(buyers, flip.sum())  # injected orders copy a random real buyer's basket
    y[flip], rev[flip], orders[flip] = 1, rev0[donors], ord0[donors]
    return b, y, rev, orders


def ztest(b, y):
    return abkit.ztest_proportions(y[~b].sum(), (~b).sum(), y[b].sum(), b.sum())


def repeat(lift):
    """Operating characteristics over many re-randomizations."""
    rng = np.random.default_rng(SEED + 1)
    est, adj_est, sig, adj_sig, cover = [], [], [], [], []
    for _ in range(N_SIMS):
        b, y, *_ = simulate(rng, lift)
        r = ztest(b, y)
        ya, _ = abkit.cuped(y, X)
        c = abkit.ttest_means(ya[~b], ya[b])
        est.append(r.diff), adj_est.append(c.diff)
        sig.append(r.p_value < 0.05), adj_sig.append(c.p_value < 0.05)
        cover.append(r.ci_low <= lift <= r.ci_high)
    return {"true_lift": lift, "mean_estimate": np.mean(est), "share_significant": np.mean(sig),
            "ci_coverage": np.mean(cover), "mean_estimate_cuped": np.mean(adj_est),
            "share_significant_cuped": np.mean(adj_sig),
            "planned_power": abkit.power(base, lift, n // 2) if lift else 0.05}


def readout(lift):
    b, y, rev, orders = simulate(np.random.default_rng(SEED), lift)
    r = ztest(b, y)
    ya, reduction = abkit.cuped(y, X)
    _, red_single = abkit.cuped(y, X[:, 0])
    srm_p, srm_ok = abkit.srm_check((~b).sum(), b.sum())
    rpu = abkit.ttest_means(rev[~b], rev[b])
    aov = abkit.ratio_test(rev[~b], orders[~b], rev[b], orders[b])
    aov_a = rev[~b].sum() / orders[~b].sum()
    need = abkit.sample_size(base, lift)
    return {
        "true_lift": lift, "n_a": int((~b).sum()), "n_b": int(b.sum()), "srm_p": srm_p, "srm_ok": srm_ok,
        "conv_a": y[~b].mean(), "conv_b": y[b].mean(), "ztest": vars(r),
        "bootstrap_ci": abkit.bootstrap_diff(y[~b], y[b]),
        "cuped": vars(abkit.ttest_means(ya[~b], ya[b])),
        "cuped_variance_reduction": reduction, "cuped_variance_reduction_prior_sessions_only": red_single,
        "needed_per_arm": need, "needed_per_arm_cuped": int(np.ceil(need * (1 - reduction))),
        "revenue_per_user": vars(rpu), "revenue_per_user_a": rev[~b].mean(),
        "aov": vars(aov), "aov_a": aov_a,
        "guardrail_revenue_per_user_max_drop_5pct": abkit.guardrail(rpu, rev[~b].mean(), 0.05),
        "guardrail_aov_max_drop_5pct": abkit.guardrail(aov, aov_a, 0.05),
    }


save_json("experiment", {
    "checkout_users": n, "baseline_conversion": base,
    "users_with_prior_session": (pre.sessions > 0).mean(),
    "mde_80pct_power": abkit.mde(base, n // 2),
    "readout_plus_3_points": readout(0.03),
    "readout_plus_3_percent_relative": readout(0.03 * base),
    "repeated_plus_3_points": repeat(0.03),
    "repeated_plus_3_percent_relative": repeat(0.03 * base),
    "repeated_no_effect": repeat(0.0),
})
