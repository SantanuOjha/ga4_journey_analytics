"""Low / base / high revenue scenarios for (1) the top friction fix and (2) rolling out variant B.

Monthly, not annual: the window is 8 weeks that include the holidays.
The B lift is SIMULATED, so scenario 2 shows the method, not a real forecast.
"""
import json

import pandas as pd

from common import CLEAN_END, CLEAN_START, RESULTS, load_sessions, save_json

M = 365.25 / 12
s = load_sessions()
clean = s[s.session_date.between(CLEAN_START, CLEAN_END)]
jan = clean[clean.session_date >= "2021-01-01"]  # post-holiday run rate


def per_month(d, values):
    days = (d.session_date.max() - d.session_date.min()).days + 1
    return float(values.sum()) * M / days


worst = json.loads((RESULTS / "friction_worst_step.json").read_text())
ab = json.loads((RESULTS / "experiment.json").read_text())["readout_plus_3_points"]["ztest"]
rev_per_purchase = clean.loc[clean.did_purchase, "revenue_usd"].sum() / clean.did_purchase.sum()

# gap_closed: share of the gap to the best week that the fix closes
# marginal:   how well the extra users convert later, relative to today's users
# realised:   share of the test lift that survives rollout
SCENARIOS = {
    "low": ("January", jan, dict(gap_closed=0.25, marginal=0.25, b_lift=ab["ci_low"], realised=0.5)),
    "base": ("clean window", clean, dict(gap_closed=0.50, marginal=0.50, b_lift=ab["diff"], realised=0.8)),
    "high": ("clean window", clean, dict(gap_closed=0.50, marginal=1.00, b_lift=ab["ci_high"], realised=1.0)),
}
rows = []
for name, (label, v, a) in SCENARIOS.items():
    lift = worst["relative_lift_half_gap"] * (a["gap_closed"] / 0.5) * a["marginal"]
    closed = v[v.reached_purchase]
    checkouts = per_month(v, v.did_begin_checkout)
    extra = a["b_lift"] * a["realised"] * checkouts
    rows.append({
        "scenario": name, "volume": label, **a,
        "friction_orders_per_month": lift * per_month(v, closed.orders),
        "friction_revenue_per_month": lift * per_month(v, closed.revenue_usd),
        "checkout_sessions_per_month": checkouts,
        "b_purchase_sessions_per_month": extra,
        "b_revenue_per_month": extra * rev_per_purchase,
    })
pd.DataFrame(rows).to_csv(RESULTS / "impact_scenarios.csv", index=False)
save_json("impact", {"revenue_per_purchase_session": rev_per_purchase, "friction_step": worst["step"], "scenarios": rows})
