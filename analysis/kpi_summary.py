"""Headline KPIs quoted in the README and memo, with 95% CIs, and sizing of the next experiment."""
import sys

import numpy as np
import pandas as pd

from common import CLEAN_END, CLEAN_START, RESULTS, ROOT, load_sessions, save_json

sys.path.insert(0, str(ROOT))
import abkit  # noqa: E402

B = 1000
rng = np.random.default_rng(42)


def kpi(name, **kw):
    return pd.read_csv(RESULTS / "kpi" / f"{name}.csv", **kw)


def user_rate(hit, n):
    """Rate with one row per user: resampling 0/1 rows is exactly a binomial draw."""
    return {"rate": hit / n, "ci": np.quantile(rng.binomial(int(n), hit / n, B) / n, [0.025, 0.975]).tolist()}


def session_ratio(d, num, den=None):
    """Ratio over sessions, resampling users (Poisson bootstrap)."""
    g = pd.DataFrame({"u": d.user_pseudo_id, "num": num.astype(float),
                      "den": 1.0 if den is None else den.astype(float)}).groupby("u").sum().to_numpy()
    boot = [(g.T @ rng.poisson(1, len(g))) for _ in range(B)]
    return {"rate": g[:, 0].sum() / g[:, 1].sum(),
            "ci": np.quantile([n / m for n, m in boot], [0.025, 0.975]).tolist()}


s = load_sessions()
c = s[s.session_date.between(CLEAN_START, CLEAN_END)]
users = c.user_pseudo_id.nunique()
au = kpi("kpi_active_users", parse_dates=["day"])
au = au[au.day.between(CLEAN_START, CLEAN_END)]
act, ret = kpi("kpi_activation"), kpi("kpi_retention")
d7, d28 = ret.dropna(subset="d7_users"), ret.dropna(subset="d28_users")
per_user_revenue = c.groupby("user_pseudo_id").revenue_usd.sum().to_numpy()
rpu_boot = [per_user_revenue @ w / w.sum() for w in (rng.poisson(1, users) for _ in range(B))]

# next experiment: product-page change, unit = item viewer, metric = add_to_cart (January pace)
jan = c[(c.session_date >= "2021-01-01") & c.did_view_item]
viewers = jan.groupby("user_pseudo_id").did_add_to_cart.max()
weeks = ((CLEAN_END - pd.Timestamp("2021-01-01")).days + 1) / 7
need = abkit.sample_size(viewers.mean(), 0.10 * viewers.mean())

save_json("kpi_summary", {
    "window": f"{CLEAN_START.date()} to {CLEAN_END.date()}",
    "sessions": len(c), "users": users,
    "avg_dau": au.dau.mean(), "avg_wau": au.wau.mean(), "avg_mau": au.mau.mean(), "avg_stickiness": au.stickiness.mean(),
    "activation": user_rate(act.activated_users.sum(), act.new_users.sum()),
    "d7_retention_all_observed_cohorts": user_rate(d7.d7_users.sum(), d7.new_users.sum()),
    "d28_retention_all_observed_cohorts": user_rate(d28.d28_users.sum(), d28.new_users.sum()),
    "end_to_end_closed": session_ratio(c, c.reached_purchase, c.reached_session_start),
    "session_conversion_open": session_ratio(c, c.did_purchase),
    "search_session_adoption": session_ratio(c, c.searches > 0),
    "promo_view_session_adoption": session_ratio(c, c.promo_views > 0),
    "promo_click_session_adoption": session_ratio(c, c.promo_clicks > 0),
    "orders": c.orders.sum(), "revenue": c.revenue_usd.sum(),
    "revenue_per_user": {"value": per_user_revenue.mean(), "ci": np.quantile(rpu_boot, [0.025, 0.975]).tolist()},
    "aov": session_ratio(c, c.revenue_usd, c.orders),
    "next_experiment": {"january_item_viewers": len(viewers), "viewers_per_week": len(viewers) / weeks,
                        "baseline_add_to_cart_per_viewer": viewers.mean(), "target": "+10% relative",
                        "needed_per_arm": need, "weeks": 2 * need / (len(viewers) / weeks)},
})
